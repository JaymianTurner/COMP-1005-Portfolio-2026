from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class ScoreEvent:
    """Events that add score, used for scoring animations.
            Shows kind of event, amount, and source."""
    kind: str
    amount: float
    source: object


class ScoreContext:
    def __init__(self, player, scoring_cards: list, held_cards: list, h_type, h_type_lvl: int,
                 jokers: list, hands: int, discards: int, on_event: Callable[["ScoreContext", ScoreEvent], None] | None = None):

        self.game = player

        self.scoring_cards = scoring_cards
        self.held_cards = held_cards

        self.hand_type = h_type

        self.jokers = list(jokers)
        self.joker_max = player.joker_max

        self.hands = hands
        self.discards = discards

        # Function to call when a scoring event occours,
        # Usually set to rounds '__on_score_event' which animates scoring.
        self.on_event = on_event

        # Any extra hand type levels above base?
        extra_levels = h_type_lvl - 1
        # Add chips and mult from hand type, add extra if there are any extra levels.
        self.chips = h_type.base_chips + h_type.level_chips * \
            extra_levels if h_type is not None else 0
        self.mult = h_type.base_mult + h_type.level_mult * \
            extra_levels if h_type is not None else 0

        self.money = 0

        # Source of ScoreEvents.
        self.source = None

    def emit(self, kind: str, amount: float = 0):
        """Emit scoring event to on_event function."""
        if self.on_event:
            self.on_event(self, ScoreEvent(kind, amount, self.source))

    def add_chips(self, n):
        """Add Chips to context score."""
        self.chips += n
        self.emit("chips", n)

    def add_mult(self, n):
        """Add Mult to context score."""
        self.mult += n
        self.emit("mult", n)

    def x_mult(self, n):
        """Add xMult to context score."""
        self.mult *= n
        self.emit("xmult", n)

    def add_money(self, n):
        """Add Money to context score."""
        self.money += n
        self.emit("money", n)

    def go_extinct(self, joker):
        """Remove joker, and emit "extinct" event.
        (Used only by Gros Michel and Cavendish jokers)."""
        self.game.remove_joker_by_ref(joker, False)
        self.emit("extinct")
