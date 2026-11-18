
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

import round as round_module
from round import Round, popup_text, ante_requirements, MAX_SELECTED, STEP_TIME

# Visible markers instead of real escape codes, so expected strings are readable.
FAKE_ANSI = SimpleNamespace(
    BLUE="<blue>", RED="<red>", GOLD="<gold>", GREEN="<green>", FG="</fg>",
    REVERSE="<rev>", UNREVERSE="</rev>", DIM="<dim>", UNDIM="</dim>", CLEAR="<clear>",
)
FAKE_HELPERS = SimpleNamespace(fmt=lambda n: f"{n:g}", vis_len=len)


class FakeCard:
    def __init__(self, label="C", rank=0, base_chips=10, bonus_chips=0, bonus_mult=0):
        self.label, self.rank = label, rank
        self.base_chips, self.bonus_chips, self.bonus_mult = base_chips, bonus_chips, bonus_mult
        self.long_name = f"Long {label}"

    def __str__(self):
        return self.label


class EqCard(FakeCard):
    """A card that compares equal to any other card of the same rank (like a value-based __eq__)."""

    def __eq__(self, other):
        return isinstance(other, EqCard) and self.rank == other.rank
    __hash__ = None


class FakeDeck:
    def __init__(self, cards=None):
        self.cards = list(cards or [])
        self.shuffled = False

    def shuffle(self):
        self.shuffled = True


class FakeHand:
    SIZE = 8

    def __init__(self, deck):
        self.deck = deck
        self.cards = []
        self.fill_calls = 0
        self.sort_calls = 0

    def fill_hand(self):
        self.fill_calls += 1
        while len(self.cards) < self.SIZE and self.deck.cards:
            self.cards.append(self.deck.cards.pop())

    def sort_rank(self):
        self.sort_calls += 1


class FakePlayer:
    def __init__(self, deck=None):
        self.round, self.ante = 1, 1
        self.deck = deck if deck is not None else FakeDeck()
        self.jokers, self.joker_max = [], 5
        self.money = 4
        self.hand_type_levels = {"Pair": 1, "High Card": 1}
        self.joker_interact = Mock()


class FakeBlind:
    def __init__(self, name="Small Blind", desc="no effect", requirement_multiplier=1, reward=3):
        self.name, self.desc = name, desc
        self.requirement_multiplier, self.reward = requirement_multiplier, reward


class FakeScoreEvent:
    def __init__(self, kind="", amount=0, source=None):
        self.kind, self.amount, self.source = kind, amount, source


class FakeScoreContext:
    def __init__(self, player, scoring, held, h_type, level, jokers, hands, discards, on_event=None):
        self.player, self.scoring, self.held, self.h_type, self.level = player, scoring, held, h_type, level
        self.jokers, self.hands, self.discards, self.on_event = jokers, hands, discards, on_event
        self.chips, self.mult, self.money = 30, 4, 0


def make_engine(score=100, money=0):
    """Fake ScoringEngine that records the contexts it was given."""
    class Engine:
        calls = []

        @classmethod
        def score_hand(cls, ctx):
            cls.calls.append(ctx)
            ctx.money = money
            return score
    return Engine


def make_hand_types():
    """Fake hand type hierarchy: Pair (priority 2) beats High Card (priority 1)."""
    class Base:
        pass

    class HighCard(Base):
        name, priority = "High Card", 1
        base_chips, level_chips, base_mult, level_mult = 5, 10, 1, 1

        @staticmethod
        def evaluate(cards):
            return [max(cards, key=lambda c: c.rank)]

    class Pair(Base):
        name, priority = "Pair", 2
        base_chips, level_chips, base_mult, level_mult = 10, 15, 2, 1

        @staticmethod
        def evaluate(cards):
            for a in cards:
                for b in cards:
                    if a is not b and a.rank == b.rank:
                        # deliberately reversed, eval_selection must re-order
                        return [b, a]
            return None

    # __subclasses__ only holds weak references
    Base.keep_alive = [HighCard, Pair]
    return SimpleNamespace(HandType=Base, HighCard=HighCard, Pair=Pair)


@pytest.fixture(autouse=True)
def env(monkeypatch):
    e = SimpleNamespace(
        sleep=Mock(), types=make_hand_types(), engine=make_engine())
    for name, fake in dict(
            Hand=FakeHand, PlayerInfo=FakePlayer, Blind=FakeBlind,
            ScoreContext=FakeScoreContext, ScoreEvent=FakeScoreEvent,
            ScoringEngine=e.engine, hand_types=e.types,
            ANSI=FAKE_ANSI, helpers=FAKE_HELPERS, sleep=e.sleep,
    ).items():
        monkeypatch.setattr(round_module, name, fake)
    return e


@pytest.fixture
def no_hand_types(monkeypatch):
    """No hand type matches anything."""
    monkeypatch.setattr(round_module, "hand_types",
                        SimpleNamespace(HandType=type("Empty", (), {})))


@pytest.fixture
def make_round():
    def factory(cards=None, ante=1, multiplier=1, reward=3, deck_cards=None):
        player = FakePlayer(FakeDeck(deck_cards))
        player.ante = ante
        r = Round(None, player, FakeBlind(
            requirement_multiplier=multiplier, reward=reward))
        r.hand.cards = list(cards) if cards is not None else [
            FakeCard(c, rank=i) for i, c in enumerate("ABCDEFGH")]
        return r
    return factory


@pytest.fixture
def r(make_round):
    return make_round()


def quiet(round_):
    round_.ui = Mock()
    return round_


def lines_of(round_, **kw):
    return round_.render(**kw).split("\n")


class TestRound:
    @pytest.mark.parametrize("kind, expected", [
        ("chips",     "<blue>+5 chips</fg>"),
        ("mult",      "<red>+5 mult</fg>"),
        ("xmult",     "<red>x5 mult</fg>"),
        ("money",     "<gold>+$5</fg>"),
        ("retrigger", "Again!"),
        ("extinct",   "<green>Extinct!</fg>"),
    ])
    def test_each_event_kind(self, kind, expected):
        assert popup_text(FakeScoreEvent(kind, 5)) == expected

    @pytest.mark.parametrize("kind", ["", "banana"])
    def test_unknown_gives_empty(self, kind):
        assert popup_text(FakeScoreEvent(kind, 5)) == ""

    def test_amount_goes_through_fmt(self):
        assert popup_text(FakeScoreEvent("xmult", 1.5)
                          ) == "<red>x1.5 mult</fg>"

    def test_ui(self, r):
        r.ui()

    def test_on_score(self, r, ):
        r._on_score_event(FakeScoreContext(FakePlayer(), [],
                          [], None, 1, [], 0, 0), FakeScoreEvent())

    def test_init(self, r):
        with pytest.raises(TypeError):
            Round(None, "player", FakeBlind())

        with pytest.raises(TypeError):
            Round(None, FakePlayer(), "blind")

        assert (r.hands, r.discards) == (3, 3)
        assert r.round_score == 0
        assert r.selected_indexes == []
        assert r.info_select_card == -1

    @pytest.mark.parametrize("cmd", ["", "   ", "\t"])
    def test_empty_command_does_nothing_and_skips_jokers(self, r, cmd):
        assert r.command(cmd) is None
        r.player.joker_interact.assert_not_called()

    def test_unknown_command_is_ignored(self, r):
        assert r.command("hello person marking this code!!!!!") is None
        assert r.selected_indexes == []

        assert r._cmd_info("") == True
        assert r._cmd_select("99999999999999999999999999 and 3") == False

    # --- play ---
    @pytest.mark.parametrize("alias", ["play", "p"])
    def test_play_without_selection_does_nothing(self, r, alias):
        r.play_hand = Mock()
        assert r.command(alias) is False
        r.play_hand.assert_not_called()

    @pytest.mark.parametrize("alias", ["play", "p"])
    def test_play_with_selection_plays_hand(self, r, alias):
        r.play_hand = Mock()
        r.selected_indexes = [0]
        assert r.command(alias) is True
        r.play_hand.assert_called_once()

    # --- discard ---
    @pytest.mark.parametrize("alias", ["discard", "d"])
    def test_discard_1(self, r, alias):
        r.discard_selected = Mock()
        r.selected_indexes = [0]
        assert r.command(alias) is True
        r.discard_selected.assert_called_once()

    def test_discard_2(self, r):
        r.discard_selected = Mock()
        assert r.command("d") is False
        r.discard_selected.assert_not_called()

    def test_discard_3(self, r):
        r.discard_selected = Mock()
        r.selected_indexes, r.discards = [0], 0
        assert r.command("d") is False
        r.discard_selected.assert_not_called()

    # --- info ---
    @pytest.mark.parametrize("cmd, expected", [("info 3", 2), ("i 5", 4)])
    def test_info(self, r, cmd, expected):
        assert r.command(cmd) is True
        assert r.info_select_card == expected

    def test_info_toggle(self, r):
        r.command("info 3")
        r.command("info 3")
        assert r.info_select_card == -1

    def test_info_bad_number(self, r):
        r.info_select_card = 2
        assert r.command("info banana") is False
        assert r.info_select_card == 2

    # --- select ---
    def test_numbers_select_cards(self, r):
        assert r.command("1 3") is True
        assert r.selected_indexes == [0, 2]

    def test_selecting_again_deselects(self, r):
        r.command("1 2 3")
        r.command("2")
        assert r.selected_indexes == [0, 2]

    def test_selection_is_capped_at_max_selected(self, r):
        r.command("1 2 3 4 5 6 7")
        assert r.selected_indexes == list(range(MAX_SELECTED))

    def test_can_swap_a_card_when_at_the_cap(self, r):
        r.command("1 2 3 4 5")
        r.command("1 6")  # deselect 1, then there is room for 6
        assert r.selected_indexes == [1, 2, 3, 4, 5]

    @pytest.mark.parametrize("cmd", ["1 99", "0", "9"])
    def test_out_of_range_part_changes_nothing(self, r, cmd):
        assert r.command(cmd) is False
        assert r.selected_indexes == []

    def test_bad_input_does_not_disturb_an_existing_selection(self, r):
        r.command("1 2")
        r.command("3 99")
        assert r.selected_indexes == [0, 1]

    def test_no_selection(self, r):
        assert r.eval_selection() == ([], None)

    def test_highest_priority_matching_type_wins(self, env, make_round):
        a, b, c = FakeCard("A", rank=7), FakeCard(
            "B", rank=7), FakeCard("C", rank=2)
        r = make_round([a, b, c])
        r.selected_indexes = [0, 1, 2]
        _, h_type = r.eval_selection()
        assert h_type is env.types.Pair

    def test_no_matching_type(self, r, no_hand_types):
        r.selected_indexes = [0]
        assert r.eval_selection() == ([], None)

    def test_nothing_selected_does_nothing(self, env, r):
        quiet(r).play_hand()
        assert r.hands == 3
        assert env.engine.calls == []

    def test_unmatched_selection_does_nothing(self, r, no_hand_types):
        quiet(r)
        r.selected_indexes = [0]
        r.play_hand()
        assert r.hands == 3
        assert r.selected_indexes == [0]

    def test_builds_score_context_correctly(self, env, make_round):
        a, b, c = FakeCard("A", rank=7), FakeCard(
            "B", rank=7), FakeCard("C", rank=2)
        r = quiet(make_round([a, b, c]))
        r.player.hand_type_levels["Pair"] = 3
        r.selected_indexes = [0, 1]
        r.play_hand()

        ctx = env.engine.calls[0]
        assert ctx.scoring == [a, b]
        assert ctx.held == [c]
        assert ctx.h_type is env.types.Pair
        assert ctx.level == 3
        assert ctx.jokers is r.player.jokers
        assert ctx.on_event == r._on_score_event

    def test_context_check_hand_discrad(self, env, make_round):
        r = quiet(make_round([FakeCard("A", rank=1)]))
        r.selected_indexes = [0]
        r.play_hand()
        ctx = env.engine.calls[0]
        assert (ctx.hands, ctx.discards) == (3, 3)
        assert r.hands == 2

    def test_score_money_and_cleanup(self, monkeypatch, make_round):
        monkeypatch.setattr(round_module, "ScoringEngine",
                            make_engine(score=200, money=5))
        cards = [FakeCard("A", rank=1), FakeCard(
            "B", rank=2), FakeCard("C", rank=3)]
        refill = [FakeCard("N1"), FakeCard("N2")]
        r = quiet(make_round(cards, deck_cards=refill))
        r.round_score, r.info_select_card = 50, 1
        r.selected_indexes = [0, 2]
        r.play_hand()

        assert r.round_score == 250
        assert r.player.money == 4 + 5
        assert r.hands == 2
        assert r.selected_indexes == []
        assert r.info_select_card == -1
        # A and C are gone, B stayed, and the hand was topped back up from the deck.
        labels = [c.label for c in r.hand.cards]
        assert "A" not in labels and "C" not in labels
        assert "B" in labels
        assert sorted(labels) == ["B", "N1", "N2"]
        assert (r.hand.fill_calls, r.hand.sort_calls) == (1, 1)

    def test_equal_looking_cards_are_removed_by_identity(self, make_round):
        first, second, other = EqCard("A", rank=5), EqCard(
            "A", rank=5), EqCard("B", rank=1)
        r = quiet(make_round([first, second, other]))
        r.selected_indexes = [1]
        r.play_hand()
        assert len(r.hand.cards) == 2
        assert any(c is first for c in r.hand.cards)
        assert not any(c is second for c in r.hand.cards)

    def test_discard_removes_selected_and_spends_a_discard(self, make_round):
        cards = [FakeCard("A"), FakeCard("B"), FakeCard("C")]
        r = make_round(cards, deck_cards=[FakeCard("N1")])
        r.selected_indexes, r.info_select_card = [0, 1], 2
        r.discard_selected()

        assert sorted(c.label for c in r.hand.cards) == ["C", "N1"]
        assert r.discards == 2
        assert r.hands == 3            # discarding never costs a hand
        assert r.selected_indexes == []
        assert r.info_select_card == -1
        assert (r.hand.fill_calls, r.hand.sort_calls) == (1, 1)

    @pytest.mark.parametrize("score", [0, 1, 7, 100, 12345])
    def test_score_tally_ends_exactly_on_the_new_total(self, r, score):
        quiet(r)
        r.round_score = 20
        r._tally_score(score, Mock())
        assert r.round_score == 20 + score

    def test_money_tally_adds_the_reward_one_dollar_at_a_time(self, r):
        quiet(r)
        r.player.money = 10
        r._tally_money(3)
        assert r.player.money == 13
        assert r.ui.call_args_list == [
            call(blind_reward_tally_countdown=k, won=True) for k in (1, 2, 3)]

    def test_money_tally_with_no_reward(self, r):
        quiet(r)
        r.player.money = 10
        r._tally_money(0)
        assert r.player.money == 10
        r.ui.assert_not_called()

    def test_lose(self, r):
        quiet(r).hands = 0
        assert r.round_loop() is False

    def test_stops_as_soon_as_goal_is_met(self, r, monkeypatch):
        quiet(r)
        r.command = Mock(side_effect=lambda _: setattr(
            r, "round_score", r.goal))
        monkeypatch.setattr("builtins.input", Mock(return_value="p"))
        assert r.round_loop() is True
        assert r.command.call_count == 1

    def test_win(self, make_round):
        r = quiet(make_round(reward=4))
        r.hand.cards = []
        r.round_loop = Mock(return_value=True)
        r.player.money = 0

        assert r.start() is True
        assert r.deck.shuffled
        assert (r.hand.fill_calls, r.hand.sort_calls) == (1, 1)
        r.ui.assert_any_call(won=True)
        assert r.player.money == 4

    def test_loss_pays_nothing(self, r):
        quiet(r)
        r.round_loop = Mock(return_value=False)
        r.player.money = 0

        assert r.start() is False
        assert r.player.money == 0
        r.ui.assert_not_called()

    def test_header(self, make_round):
        r = make_round(ante=3, multiplier=1.5)
        r.player.round, r.player.ante, r.player.money, r.round_score = 7, 3, 12, 99
        lines = lines_of(r)
        assert lines[0] == "Round 7 <dim>|</dim> Ante 3/8"
        assert lines[2] == "Small Blind <dim>(no effect)</dim>"
        assert lines[3] == "Score at least : 𖥕 4200 <dim>|</dim> Reward : $$$"
        assert lines[5] == "Round Score : 𖥕 99 <dim>|</dim> $12"

    def test_goal_is_shown_as_a_whole_number(self, make_round):
        r = make_round(ante=1, multiplier=1.5)   # 450.0
        assert "𖥕 450 " in lines_of(r)[3]
        assert "450.0" not in lines_of(r)[3]

    def test_won_replaces_blind_name(self, r):
        assert lines_of(r, won=True)[2].startswith(
            "<rev>Blind Defeated!</rev> ")

    def test_reward_counts_down_during_the_money_tally(self, make_round):
        r = make_round(reward=3)
        assert lines_of(r, blind_reward_tally_countdown=2)[
            3].endswith("Reward : $")
        assert lines_of(r, blind_reward_tally_countdown=3)[
            3].endswith("Reward : ")

    def test_empty_joker_slots(self, r):
        assert lines_of(r)[7] == "Jokers : [] [] [] [] [] <dim>(0/5)</dim>"

    def test_jokers_fill_slots_and_active_one_is_highlighted(self, r):
        r.player.jokers = ["Joker", "Mime"]
        assert lines_of(
            r)[7] == "Jokers : [Joker] [Mime] [] [] [] <dim>(2/5)</dim>"
        line = lines_of(r, event=FakeScoreEvent("mult", 4, "Mime"))[7]
        assert line == "Jokers : [Joker] <rev>[Mime]</rev> [] [] [] <dim>(2/5)</dim>"

    def test_no_hand_name_and_zero_chips_mult_without_selection(self, r):
        lines = lines_of(r)
        assert lines[8] == ""
        assert lines[9] == "<blue>0</fg> <dim>x</dim> <red>0</fg>"

    def test_hand_name_level_and_base_values_come_from_the_hand_type(self, make_round):
        r = make_round([FakeCard("A", rank=7), FakeCard("B", rank=7)])
        r.selected_indexes = [0, 1]
        r.player.hand_type_levels["Pair"] = 2
        lines = lines_of(r)
        assert lines[8] == "Pair <dim>lvl.2</dim>"
        # chips = 10 + 15*(2-1), mult = 2 + 1*(2-1)
        assert lines[9] == "<blue>25</fg> <dim>x</dim> <red>3</fg>"

    def test_chips_mult_come_from_the_context_while_scoring(self, r):
        ctx = FakeScoreContext(*[None] * 8)
        ctx.chips, ctx.mult = 42.5, 6
        assert lines_of(r, ctx=ctx)[
            9] == "<blue>42.5</fg> <dim>x</dim> <red>6</fg>"

    def test_popup_with_and_without_source(self, r):
        assert lines_of(r, event=FakeScoreEvent("chips", 5, "Joker"))[
            12] == "Joker : <blue>+5 chips</fg>"
        assert lines_of(r, event=FakeScoreEvent("chips", 5, None))[
            12] == "<blue>+5 chips</fg>"
        assert lines_of(r, event=FakeScoreEvent("", 5, "Joker"))[12] == ""
        assert lines_of(r)[12] == ""

    def test_card_rows_split_selected_from_held(self, make_round):
        r = make_round([FakeCard("A"), FakeCard("B"), FakeCard("C")])
        r.selected_indexes = [1]
        lines = lines_of(r)
        assert lines[15] == "  B  "
        assert lines[16] == "A   C"

    def test_active_card_is_highlighted_wherever_it_sits(self, make_round):
        cards = [FakeCard("A"), FakeCard("B")]
        r = make_round(cards)
        r.selected_indexes = [1]
        assert lines_of(r, event=FakeScoreEvent("chips", 1, cards[1]))[
            15] == "  <rev>B</rev>"
        assert lines_of(r, event=FakeScoreEvent("chips", 1, cards[0]))[
            16] == "<rev>A</rev>  "

    @pytest.mark.parametrize("sel", [-1, 8, 99])
    def test_info_panel_hidden_by_default_and_when_out_of_range(self, r, sel):
        r.info_select_card = sel
        assert len(lines_of(r)) == 18

    def test_info_panel_points_at_the_selected_card(self, make_round):
        r = make_round([FakeCard(c) for c in "ABCD"])
        r.info_select_card = 1
        lines = lines_of(r)
        # 4 cards of width 1 -> total width 7; card 1 starts at column 2.
        assert lines[17] == "<dim>──↑────"
        assert lines[18] == "Long B"
        assert lines[19] == "Base Chips : 𖥕 10</dim>"
        assert len(lines) == 21   # + the hands/discards line

    def test_info_panel_only_shows_bonuses_that_exist(self, make_round):
        r = make_round(
            [FakeCard("A", bonus_chips=30, bonus_mult=4), FakeCard("B")])
        r.info_select_card = 0
        text = r.render()
        assert "<dim>Bonus Chips : 𖥕 30</dim>" in text
        assert "<dim>Bonus Mult  : 4</dim>" in text
        r.info_select_card = 1
        assert "Bonus" not in r.render()

    def test_hands_and_discards_line_is_last(self, r):
        r.hands, r.discards = 2, 1
        assert lines_of(
            r)[-1] == "Hands : <blue>2</fg> <dim>|</dim> Discards : <red>1</fg>"

    def test_rejects_wrong_ctx_or_event_type(self, r):
        with pytest.raises(TypeError):
            r.render(ctx="nope")
        with pytest.raises(TypeError):
            r.render(event=object())
        with pytest.raises(TypeError):
            r.ui(ctx=object())
