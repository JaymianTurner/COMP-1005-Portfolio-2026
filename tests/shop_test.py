"""Tests for shop.py (pytest).

Everything shop.py depends on (PlayerInfo, the Joker classes, the ANSI constants) is swapped
for a small fake, and randomness is injected, so these tests only check Shop's own logic.

Run with:  python -m pytest test_shop.py -v
"""
import random
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import shop as shop_module
from shop import Shop, ShopRNG


# ----------------------------------------------------------------------
#   Fakes
# ----------------------------------------------------------------------

def make_joker(name, cost):
    """A joker class like the real ones: name and cost live on the class, str() of an instance is its name."""
    return type(name, (), {"name": name, "cost": cost, "__str__": lambda self: self.name})


class FakeDeck:
    def __init__(self):
        self.calls = []

    def restore(self):
        self.calls.append("restore")

    def enhance_rand_card(self, chips, mult):
        self.calls.append(("enhance", chips, mult))


class FakePlayer:
    def __init__(self):
        self.round, self.ante = 1, 1
        self.money = 20
        self.jokers, self.joker_max = [], 5
        self.deck = FakeDeck()
        self.joker_interact = Mock()


class FakeRNG:
    """choice() always returns the item at a fixed position (default: the first)."""

    def __init__(self, position=0):
        self.position, self.seen = position, []

    def choice(self, seq):
        self.seen.append(list(seq))
        return seq[self.position]


# Visible markers instead of real escape codes, so expected strings are readable.
MARKERS = dict(CLEAR="<clear>", DIM="<dim>", UNDIM="</dim>",
               GOLD="<gold>", FG="</fg>", BLINK="<blink>", UNBLINK="</blink>")


# ----------------------------------------------------------------------
#   Fixtures
# ----------------------------------------------------------------------

@pytest.fixture
def pool():
    """Four fake jokers, A-D, costing 2-5."""
    return [make_joker(n, c) for n, c in zip("ABCD", (2, 3, 4, 5))]


@pytest.fixture(autouse=True)
def env(monkeypatch):
    """Swap in fakes for everything shop.py imports, and the ANSI codes for readable markers."""
    base = type("Joker", (), {})
    monkeypatch.setattr(shop_module, "PlayerInfo", FakePlayer)
    monkeypatch.setattr(shop_module, "jokers", SimpleNamespace(Joker=base))
    for name, value in MARKERS.items():
        monkeypatch.setattr(shop_module, name, value)
    return SimpleNamespace(joker_base=base)


@pytest.fixture
def make_shop(pool):
    """Builds a Shop with a deterministic first-item joker roll and the given enhancement on offer."""
    def factory(enhance="mult", player=None, rng_position=None, **kw):
        player = player or FakePlayer()
        options = ["none", "mult", "chips"]
        rng = FakeRNG(options.index(enhance)
                      if rng_position is None else rng_position)
        shop_rng = kw.pop("shop_rng", ShopRNG({1: pool}, rng=random.Random(0)))
        return Shop(player, rng=rng, shop_rng=shop_rng, **kw)
    return factory


@pytest.fixture
def shop(make_shop):
    return make_shop()


# ----------------------------------------------------------------------
#   ShopRNG
# ----------------------------------------------------------------------

class TestShopRNG:
    def test_default_pool_is_every_joker_subclass(self, env):
        a, b = type("A", (env.joker_base,), {"name": "A", "cost": 1}), type(
            "B", (env.joker_base,), {"name": "B", "cost": 1})
        assert ShopRNG().joker_pool == {1: [a, b]}

    def test_roll_joker_rejects_non_list(self, pool):
        with pytest.raises(TypeError):
            ShopRNG({1: pool}).roll_joker("A")

    def test_roll_joker_picks_from_the_pool(self, pool):
        rng = ShopRNG({1: pool}, rng=random.Random(1))
        assert {rng.roll_joker([]) for _ in range(100)} == set(pool)

    def test_roll_joker_never_returns_an_owned_joker(self, pool):
        rng = ShopRNG({1: pool}, rng=random.Random(2))
        results = {rng.roll_joker(["A", "C"]) for _ in range(100)}
        assert results == {pool[1], pool[3]}

    def test_roll_joker_uses_the_injected_rng_over_available_jokers_only(self, pool):
        fake = FakeRNG(position=0)
        assert ShopRNG({1: pool}, rng=fake).roll_joker(["A"]) is pool[1]
        assert fake.seen == [pool[1:]]

    def test_roll_joker_returns_none_when_everything_is_owned(self, pool):
        assert ShopRNG({1: pool}).roll_joker(["A", "B", "C", "D"]) is None

    def test_roll_joker_returns_none_for_an_empty_pool(self):
        assert ShopRNG({1: []}).roll_joker([]) is None

    def test_roll_shop_rejects_bad_argument_types(self, pool):
        rng = ShopRNG({1: pool})
        with pytest.raises(TypeError):
            rng.roll_shop("A")
        with pytest.raises(TypeError):
            rng.roll_shop([], slots="3")

    def test_roll_shop_defaults_to_three_distinct_jokers(self, pool):
        rng = ShopRNG({1: pool}, rng=random.Random(3))
        for _ in range(50):
            rolled = rng.roll_shop([])
            assert len(rolled) == 3
            assert len(set(rolled)) == 3

    def test_roll_shop_excludes_owned_jokers(self, pool):
        rng = ShopRNG({1: pool}, rng=random.Random(4))
        for _ in range(50):
            assert all(j.name != "A" for j in rng.roll_shop(["A"]))

    def test_roll_shop_respects_slot_count(self, pool):
        rng = ShopRNG({1: pool})
        assert rng.roll_shop([], slots=0) == []
        assert len(rng.roll_shop([], slots=2)) == 2

    def test_roll_shop_does_not_crash_or_pad_when_the_pool_runs_out(self, pool):
        # Regression: once roll_joker returned None, the next slot's `j.name` raised AttributeError.
        rolled = ShopRNG({1: pool}, rng=random.Random(5)
                         ).roll_shop(["A", "B"], slots=3)
        assert sorted(j.name for j in rolled) == ["C", "D"]

    def test_roll_shop_with_everything_owned_is_empty(self, pool):
        assert ShopRNG({1: pool}).roll_shop(["A", "B", "C", "D"]) == []

    def test_roll_shop_does_not_modify_the_owned_list(self, pool):
        owned = ["A"]
        ShopRNG({1: pool}).roll_shop(owned)
        assert owned == ["A"]


class TestShop:
    def test_init(self, shop):
        with pytest.raises(TypeError):
            Shop("not a player")

        assert (shop.enhance_cost, shop.reroll_cost) == (2, 3)

    @pytest.mark.parametrize("position, expected", [(0, "none"), (1, "mult"), (2, "chips")])
    def test_enhancement_is_picked_with_the_injected_rng(self, make_shop, position, expected):
        assert make_shop(rng_position=position).enhance == expected

    def test_items_are_rolled_on_creation(self, shop):
        assert len(shop.items) == 3

    def test_owned_jokers_are_not_offered(self, make_shop, pool):
        player = FakePlayer()
        player.jokers = [pool[0]()]
        shop = make_shop(player=player)
        assert pool[0] not in shop.items
        assert sorted(j.name for j in shop.items) == ["B", "C", "D"]

    def test_default_shop_rng_shares_the_injected_rng(self):
        fake = FakeRNG()
        shop = Shop(FakePlayer(), rng=fake)
        assert shop.shop_rng.rng is fake

    def test_replaces_the_items(self, shop):
        shop.items = []
        shop.roll_items()
        assert len(shop.items) == 3

    def test_excludes_what_the_player_owns_at_roll_time(self, shop, pool):
        shop.player.jokers.append(pool[1]())
        for _ in range(30):
            shop.roll_items()
            assert pool[1] not in shop.items

    @pytest.mark.parametrize("kind, expected_call", [("mult", ("enhance", 0, 4)), ("chips", ("enhance", 30, 0))])
    def test_pays_and_enhances(self, make_shop, kind, expected_call):
        shop = make_shop(enhance=kind)
        shop.player.money = 10
        assert shop.enhance_card() is True
        assert shop.player.money == 8
        assert shop.player.deck.calls == [expected_call]

    def test_cost_goes_up_each_time(self, shop):
        shop.enhance_card()
        shop.enhance_card()
        assert shop.enhance_cost == 4
        assert shop.player.money == 20 - 2 - 3

    def test_nothing_on_offer(self, make_shop):
        shop = make_shop(enhance="none")
        assert shop.enhance_card() is False
        assert shop.player.money == 20
        assert shop.player.deck.calls == []

    def test_cannot_afford(self, shop):
        shop.player.money = 1
        assert shop.enhance_card() is False
        assert shop.player.money == 1
        assert shop.enhance_cost == 2
        assert shop.player.deck.calls == []

    def test_can_spend_exactly_all_money(self, shop):
        shop.player.money = 2
        assert shop.enhance_card() is True
        assert shop.player.money == 0

    def test_pays_rerolls_and_raises_the_price(self, shop):
        shop.player.money = 10
        shop.items = ["stale"]
        assert shop.reroll() is True
        assert shop.player.money == 7
        assert shop.reroll_cost == 4
        assert "stale" not in shop.items and len(shop.items) == 3

    def test_buying_costs_money_and_moves_the_joker_to_the_player(self, shop, pool):
        shop.items = [pool[0], pool[1], pool[2]]      # costs 2, 3, 4
        shop.player.money = 10
        assert shop.buy_item(1) is True
        # regression: buying used to be free
        assert shop.player.money == 7
        assert [type(j) for j in shop.player.jokers] == [pool[1]]
        assert shop.items == [pool[0], pool[2]]

    @pytest.mark.parametrize("index", [-1, 3, 99])
    def test_out_of_range_index(self, shop, index):
        before = list(shop.items)
        assert shop.buy_item(index) is False
        assert shop.items == before
        assert shop.player.money == 20

    def test_cannot_buy_with_no_joker_slots_left(self, shop, pool):
        shop.items = [pool[0]]
        shop.player.jokers = [pool[1]() for _ in range(5)]
        assert shop.buy_item(0) is False
        assert shop.player.money == 20
        assert len(shop.player.jokers) == 5
        assert shop.items == [pool[0]]

    def test_can_buy_into_the_last_slot(self, shop, pool):
        shop.items = [pool[0]]
        shop.player.jokers = [pool[1]() for _ in range(4)]
        assert shop.buy_item(0) is True
        assert len(shop.player.jokers) == 5

    def test_empty_shop(self, shop):
        shop.items = []
        assert shop.buy_item(0) is False

    @pytest.mark.parametrize("cmd", ["c", "continue", "  c  "])
    def test_continue_leaves_the_shop(self, shop, cmd):
        assert shop.command(cmd) is True

    @pytest.mark.parametrize("cmd", ["", "   ", "banana", "buy", "e", "r", "b 1"])
    def test_everything_else_stays_in_the_shop(self, shop, cmd):
        assert shop.command(cmd) is False

    @pytest.mark.parametrize("cmd", ["", "c", "banana", "b 1"])
    def test_jokers_see_every_command_untouched(self, shop, cmd):
        shop.command(cmd)
        shop.player.joker_interact.assert_called_once_with(cmd)

    @pytest.mark.parametrize("cmd", ["enhance", "e"])
    def test_enhance_command(self, shop, cmd):
        shop.enhance_card = Mock()
        shop.command(cmd)
        shop.enhance_card.assert_called_once_with()

    @pytest.mark.parametrize("cmd", ["reroll", "r"])
    def test_reroll_command(self, shop, cmd):
        shop.reroll = Mock()
        shop.command(cmd)
        shop.reroll.assert_called_once_with()

    @pytest.mark.parametrize("cmd", ["buy 2", "b 2"])
    def test_buy_command_uses_one_based_numbers(self, shop, cmd):
        shop.buy_item = Mock()
        shop.command(cmd)
        shop.buy_item.assert_called_once_with(1)

    def test_buy_command_end_to_end(self, shop, pool):
        shop.items = [pool[0], pool[1]]
        shop.command("buy 1")
        assert [type(j) for j in shop.player.jokers] == [pool[0]]

    def test_buy_without_a_number_does_not_crash(self, shop):
        # Regression: used to raise IndexError.
        shop.buy_item = Mock()
        assert shop.command("buy") is False
        shop.buy_item.assert_not_called()

    @pytest.mark.parametrize("cmd", ["buy x", "buy 1.5", "b -"])
    def test_buy_with_a_non_integer_does_not_crash(self, shop, cmd):
        # Regression: used to raise ValueError.
        shop.buy_item = Mock()
        shop.command(cmd)
        shop.buy_item.assert_not_called()

    @pytest.mark.parametrize("cmd", ["buy 0", "buy -1", "buy 99"])
    def test_buy_out_of_range_changes_nothing(self, shop, cmd):
        before = list(shop.items)
        shop.command(cmd)
        assert shop.items == before
        assert shop.player.money == 20

    def test_runs_commands_until_continue(self, shop, monkeypatch):
        shop.ui = Mock()
        shop.command = Mock(side_effect=[False, False, True])
        fake_input = Mock(side_effect=["r", "e", "c"])
        monkeypatch.setattr("builtins.input", fake_input)
        shop.shop_loop()
        assert shop.ui.call_count == 3
        assert [c.args for c in shop.command.call_args_list] == [
            ("r",), ("e",), ("c",)]
        fake_input.assert_called_with("- ")

    def test_start_restores_the_deck_before_the_loop(self, shop):
        shop.shop_loop = Mock(
            side_effect=lambda: shop.player.deck.calls.append("loop"))
        shop.start()
        assert shop.player.deck.calls == ["restore", "loop"]

    def test_full_session(self, shop, pool, monkeypatch, capsys):
        shop.items = [pool[0], pool[1]]
        shop.player.money = 10
        monkeypatch.setattr("builtins.input", Mock(
            side_effect=["buy 1", "banana", "buy", "c"]))
        shop.shop_loop()
        assert shop.player.money == 8
        assert [type(j) for j in shop.player.jokers] == [pool[0]]
        assert capsys.readouterr().out.count("<clear>") == 4

    def lines(self, shop):
        return shop.render().split("\n")

    def test_header(self, shop):
        shop.player.round, shop.player.ante, shop.player.money = 4, 2, 13
        lines = self.lines(shop)
        assert lines[0] == "Round 4 <dim>|</dim> Ante 2/8"
        assert lines[1].startswith("<gold>")
        assert lines[4].endswith("</fg>")
        assert lines[6] == "<blink>Improve your run!</blink>"
        assert lines[8] == "Round Score : 𖥕 0 <dim>|</dim> $13"

    def test_empty_joker_slots(self, shop):
        assert self.lines(
            shop)[10] == "Jokers : [] [] [] [] [] <dim>(0/5)</dim>"

    def test_owned_jokers_fill_slots(self, shop, pool):
        shop.player.jokers = [pool[0](), pool[2]()]
        assert self.lines(
            shop)[10] == "Jokers : [A] [C] [] [] [] <dim>(2/5)</dim>"

    def test_items_show_cost_and_name(self, shop, pool):
        shop.items = [pool[0], pool[3]]
        assert self.lines(shop)[13] == "[($2) A] [($5) D]"

    def test_no_items(self, shop):
        shop.items = []
        assert self.lines(shop)[13] == ""

    def test_reroll_price(self, shop):
        shop.reroll_cost = 7
        assert self.lines(shop)[12] == "<dim>(Reroll : $7) Cards :</dim>"

    @pytest.mark.parametrize("kind, expected", [
        ("mult",  "($2) Enhance mult of random playing card (+4)"),
        ("chips", "($2) Enhance chips of random playing card (+30)"),
        ("none",  ""),
    ])
    def test_enhance_line(self, make_shop, kind, expected):
        assert self.lines(make_shop(enhance=kind))[15] == expected

    def test_enhance_line_shows_the_current_price(self, shop):
        shop.enhance_cost = 6
        assert self.lines(shop)[15].startswith("($6) Enhance")

    def test_hint_is_last(self, shop):
        last = self.lines(shop)[-1]
        assert last.startswith("<dim>(Hint:") and last.endswith("</dim>")
        assert "'buy N'" in last

    def test_ui_prints_clear_screen_then_frame(self, shop, capsys):
        shop.ui()
        printed = capsys.readouterr().out
        assert printed == "<clear>" + shop.render() + "\n"
