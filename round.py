#   Imports
from time import sleep

#   Local Imports
from deck import Hand
from blind import Blind
from player_info import PlayerInfo

from scoring.score_context import ScoreContext
from scoring.score_context import ScoreEvent
from scoring.scoring_engine import ScoringEngine

from helper import helpers
from helper import ansi_escapes as ANSI

import hand_types
#   ----


STEP_TIME = 0.4
MAX_SELECTED = 5

# Requirements to complete each Ante.
ante_requirements: dict[int, int] = {
    1: 300,
    2: 800,
    3: 2800,
    4: 6000,
    5: 11000,
    6: 20000,
    7: 35000,
    8: 50000
}


def popup_text(event: ScoreEvent) -> str:
    """Returns popup text to display for a score event."""
    # Format amount to 2 decimal places.
    n = helpers.fmt(event.amount)
    # Find correct popup text to display.
    match event.kind:
        case "chips": return f"{ANSI.BLUE}+{n} chips{ANSI.FG}"
        case "mult": return f"{ANSI.RED}+{n} mult{ANSI.FG}"
        case "xmult": return f"{ANSI.RED}x{n} mult{ANSI.FG}"
        case "money": return f"{ANSI.GOLD}+${n}{ANSI.FG}"
        case "retrigger": return "Again!"
        case "extinct": return f"{ANSI.GREEN}Extinct!{ANSI.FG}"
        case _: return ""  # For if event kind is empty.


class Round:
    PLAY = ("play", "p")
    DISCARD = ("discard", "d")
    INFO = ("info", "i")

    def __init__(self, game, player: PlayerInfo, blind: Blind):

        # Cannot check for game type validation,
        # As importing Game would result in a circular import loop.
        if not isinstance(player, PlayerInfo):
            raise TypeError(
                "Failed to init round - player is invalid type, please use PlayerInfo.")
        if not isinstance(blind, Blind):
            raise TypeError(
                "Failed to init round - blind is invalid type, please use Blind.")

        self.game,  self.player = game, player
        self.round, self.ante = player.round, player.ante
        self.deck = player.deck
        self.hand = Hand(self.deck)

        self.blind = blind

        self.round_score = 0

        self.hands, self.discards = 3, 3

        # Selected cards to play as a hand.
        self.selected_indexes: list[int] = []

        # Selected information card, having this set to an index
        # Shows extra information about the card.
        self.info_select_card: int = -1

        # Amount of chips needed to beat round.
        self.goal = ante_requirements[self.ante] * blind.requirement_multiplier

    def ui(self, ctx: ScoreContext | None = None, event: ScoreEvent | None = None,
           blind_reward_tally_countdown: int = 0, won: bool = False):
        """Prints the CLI representation of the current round state.
        See render() for the parameters."""
        print(ANSI.CLEAR + self.render(ctx, event,
              blind_reward_tally_countdown, won))
        print(len(self.player.deck.cards))

    def render(self, ctx: ScoreContext | None = None, event: ScoreEvent | None = None,
               blind_reward_tally_countdown: int = 0, won: bool = False) -> str:
        """Builds the CLI representation of the current round state as a string.

                :param ctx: ScoreContext to specify further information about the round.
                :param event: Current scoring event, if any, to highlight steps of scoring.
                :param blind_reward_tally_countdown: Only used for after the game has finished, and the reward tally animation is playing.
                :param won: If the round has been won.
        """
        if ctx is not None and not isinstance(ctx, ScoreContext):
            raise TypeError(
                "Failed to display Round UI - ctx type is invalid, please use ScoreContext or None.")
        if event is not None and not isinstance(event, ScoreEvent):
            raise TypeError(
                "Failed to display Round UI - event type is invalid, please use ScoreEvent or None.")

        # Object ref for joker/card that was activated on this step.
        active = event.source if event is not None else None

        card_strs = [str(c) for c in self.hand.cards]
        _, h_type = self.eval_selection()

        lines = [
            # Asterisk in front of the items unpack them from their seperate
            # lists to items in this list.
            *self._header_lines(active, blind_reward_tally_countdown, won),
            *self._hand_lines(h_type, ctx, event),
            *self._card_rows(card_strs, active),
            *self._card_info_lines(card_strs),
            self._hands_discards_line(),
        ]
        return "\n".join(lines)

    def _header_lines(self, active, blind_reward_tally_countdown: int, won: bool) -> list[str]:
        player, blind = self.player, self.blind

        name = f"{ANSI.REVERSE}Blind Defeated!{ANSI.UNREVERSE}" if won else blind.name
        reward = "$" * (blind.reward - blind_reward_tally_countdown)

        return [
            # Round/ante display, formatted "Round 1 | Ante 1/8"
            f"Round {player.round} {ANSI.DIM}|{ANSI.UNDIM} Ante {player.ante}/8",
            "",
            # Blind name and description, formatted "Blind (description)"
            f"{name} {ANSI.DIM}({blind.desc}){ANSI.UNDIM}",
            # Blind goal and reward, formatted "Score at least : 𖥕300 | Reward : $$$"
            f"Score at least : 𖥕 {int(self.goal)} {ANSI.DIM}|{ANSI.UNDIM} Reward : {reward}",
            "",
            # Round score/money display, formatted "Round Score : 𖥕0 | $0"
            f"Round Score : 𖥕 {self.round_score} {ANSI.DIM}|{ANSI.UNDIM} ${player.money}",
            "",
            self._joker_row(active),
        ]

    def _joker_row(self, active) -> str:
        """Joker display, formatted "Jokers : [] [] [] [] [] (0/5)". The active joker is highlighted."""
        player = self.player

        slots = []
        for j in player.jokers:
            text = f"[{str(j)}]"
            slots.append(
                f"{ANSI.REVERSE}{text}{ANSI.UNREVERSE}" if j is active else text)
        # Fill remaining slots so empty joker slots are displayed.
        slots += ["[]"] * (player.joker_max - len(slots))

        return f"Jokers : {' '.join(slots)} {ANSI.DIM}({len(player.jokers)}/{player.joker_max}){ANSI.UNDIM}"

    def _hand_lines(self, h_type, ctx, event) -> list[str]:
        """Hand name/level, chips x mult, and the scoring popup, plus spacing."""
        hand_name = ""
        if h_type is not None:
            hand_name = f"{h_type.name} {ANSI.DIM}lvl.{self.player.hand_type_levels[h_type.name]}{ANSI.UNDIM}"

        return [hand_name, self._chips_mult_text(h_type, ctx), "", "", self._popup_line(event), "", ""]

    def _chips_mult_text(self, h_type, ctx) -> str:
        """Chips x mult, from the live score context if scoring, otherwise from the hand type's base values."""
        if ctx is not None:
            chips, mult = helpers.fmt(ctx.chips), helpers.fmt(ctx.mult)
        elif h_type is None:
            chips, mult = 0, 0
        else:
            level = self.player.hand_type_levels[h_type.name]
            chips = h_type.base_chips + h_type.level_chips * (level - 1)
            mult = h_type.base_mult + h_type.level_mult * (level - 1)

        return f"{ANSI.BLUE}{chips}{ANSI.FG} {ANSI.DIM}x{ANSI.UNDIM} {ANSI.RED}{mult}{ANSI.FG}"

    @staticmethod
    def _popup_line(event) -> str:
        if event is None:
            return ""
        text = popup_text(event)
        if not text:
            return ""
        return f"{event.source} : {text}" if event.source is not None else text

    def _card_rows(self, card_strs: list[str], active) -> list[str]:
        """Returns [top row, bottom row].
        Top row    : Cards that are selected to be played/are being played.
        Bottom row : Cards in the players hand."""
        top, bottom = [], []

        for i, (card, text) in enumerate(zip(self.hand.cards, card_strs)):
            # Highlight the text if the card is active in the scoring process.
            shown = f"{ANSI.REVERSE}{text}{ANSI.UNREVERSE}" if card is active else text
            # Blank space same width as card.
            blank = " " * helpers.vis_len(text)

            if i in self.selected_indexes:
                top.append(shown)
                bottom.append(blank)
            else:
                top.append(blank)
                bottom.append(shown)

        return [" ".join(top), " ".join(bottom)]

    def _card_info_lines(self, card_strs: list[str]) -> list[str]:
        """Extra info panel for the card selected with the info command, empty if none selected."""
        sel = self.info_select_card
        if not 0 <= sel < len(card_strs):
            return []

        widths = [helpers.vis_len(c) for c in card_strs]
        total_len = sum(widths) + (len(widths) - 1)

        offset = sum(w + 1 for w in widths[:sel])
        after = max(total_len - offset - 1, 0)

        info = self.hand.cards[sel]
        lines = [
            f"{ANSI.DIM}{'─' * offset}↑{'─' * after}",
            f"{info.long_name}",
            f"Base Chips : 𖥕 {info.base_chips}{ANSI.UNDIM}",
        ]
        if info.bonus_chips:
            lines.append(
                f"{ANSI.DIM}Bonus Chips : 𖥕 {info.bonus_chips}{ANSI.UNDIM}")
        if info.bonus_mult:
            lines.append(
                f"{ANSI.DIM}Bonus Mult  : {info.bonus_mult}{ANSI.UNDIM}")
        return lines

    def _hands_discards_line(self) -> str:
        return f"Hands : {ANSI.BLUE}{self.hands}{ANSI.FG} {ANSI.DIM}|{ANSI.UNDIM} Discards : {ANSI.RED}{self.discards}{ANSI.FG}"

    def start(self) -> bool:
        """Plays the round. Returns True if the blind was beaten, False otherwise."""
        self.deck.shuffle()
        self._refill_hand()

        if not self.round_loop():
            return False

        self.ui(won=True)
        sleep(STEP_TIME * 2)
        self._tally_money(self.blind.reward)
        return True

    def round_loop(self) -> bool:
        while True:
            if self.round_score >= self.goal:
                return True
            if self.hands <= 0:
                return False

            self.ui()
            self.command(input("- "))

    def command(self, command: str):
        """Runs a command string. Returns True/False for whether it did anything,
        or None if the command was empty/not recognised."""
        parts = command.split()
        if not parts:
            return

        self.player.joker_interact(command)

        name, args = parts[0], parts[1:]

        if name in self.PLAY:
            return self._cmd_play()
        elif name in self.DISCARD:
            return self._cmd_discard()
        elif name in self.INFO:
            return self._cmd_info(args)
        elif name.isdigit():
            return self._cmd_select(parts)

    def _cmd_play(self) -> bool:
        if self.selected_indexes:
            self.play_hand()
            return True
        return False

    def _cmd_discard(self) -> bool:
        if self.selected_indexes and self.discards > 0:
            self.discard_selected()
            return True
        return False

    def _cmd_info(self, args: list[str]) -> bool:
        if not args:
            self.info_select_card = -1
            return True
        try:
            card = int(args[0]) - 1
        except ValueError:
            return False
        # Selecting the same card again toggles the info panel off
        self.info_select_card = -1 if card == self.info_select_card else card
        return True

    def _cmd_select(self, parts: list[str]) -> bool:
        # Parse and validate everything first so a bad value doesn't leave
        # the selection half-modified.
        try:
            indexes = [int(p) - 1 for p in parts]
        except ValueError:
            return False

        if not all(0 <= i < len(self.hand.cards) for i in indexes):
            return False

        for i in indexes:
            if i in self.selected_indexes:
                self.selected_indexes.remove(i)
            elif len(self.selected_indexes) < MAX_SELECTED:
                self.selected_indexes.append(i)
        return True

    def play_hand(self):
        scoring, h_type = self.eval_selection()
        if h_type is None:
            return

        played = self._selected_cards()
        held = [c for i, c in enumerate(
            self.hand.cards) if i not in self.selected_indexes]

        level = self.player.hand_type_levels[h_type.name]
        ctx = ScoreContext(self.player, scoring, held, h_type, level, self.player.jokers,
                           self.hands, self.discards, on_event=self._on_score_event)

        self.hands -= 1
        self.info_select_card = -1

        score = ScoringEngine.score_hand(ctx)

        self._tally_score(score, ctx)

        self.player.money += ctx.money

        self._remove_cards(played)
        self.selected_indexes.clear()
        self._refill_hand()

    def discard_selected(self):
        self._remove_cards(self._selected_cards())

        self.selected_indexes.clear()
        self.info_select_card = -1
        self.discards -= 1
        self._refill_hand()

    def _selected_cards(self) -> list:
        """The currently selected cards, in hand order."""
        cards = self.hand.cards
        return [cards[i] for i in sorted(self.selected_indexes)]

    def _remove_cards(self, to_remove: list):
        """Removes the given card objects from the hand.
        Matches by identity, so equal-looking duplicate cards are never confused."""
        ids = {id(c) for c in to_remove}
        self.hand.cards[:] = [c for c in self.hand.cards if id(c) not in ids]

    def _refill_hand(self):
        self.hand.fill_hand()
        self.hand.sort_rank()

    def _on_score_event(self, ctx: ScoreContext, event: ScoreEvent):
        self.ui(ctx, event)
        sleep(STEP_TIME)

    def _tally_score(self, score: int, ctx: ScoreContext):
        start, steps = self.round_score, 15
        for k in range(1, steps + 1):
            self.round_score = start + round(score * k / steps)
            self.ui(ctx)
            sleep(0.03)
        sleep(STEP_TIME)

    def _tally_money(self, money: int):
        start, steps = self.player.money, money
        for k in range(1, steps + 1):
            self.player.money = start + round(money * k / steps)
            self.ui(blind_reward_tally_countdown=k, won=True)
            sleep(0.1)
        sleep(STEP_TIME * 2)

    def eval_selection(self):
        """Returns (scoring cards, hand type) for the selected cards, or ([], None)."""
        cards = self._selected_cards()
        if not cards:
            return [], None

        for hand_type in sorted(hand_types.HandType.__subclasses__(), key=lambda h: h.priority, reverse=True):
            scoring = hand_type.evaluate(cards)
            if scoring is not None:
                position = {id(c): i for i, c in enumerate(cards)}
                scoring = sorted(
                    scoring, key=lambda c: position.get(id(c), len(cards)))
                return scoring, hand_type

        return [], None
