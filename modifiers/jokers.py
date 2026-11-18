from scoring.score_context import ScoreContext
from card import Card


import hand_types
import random

from abc import ABC, abstractmethod

# Base class for anything that reacts to scoring.
# Card enhancements or jokers, etc...

# Objects that inherit from this can choose to override any of the hooks depending on the effect.


class Modifier(ABC):

    # Trigger for card scored while in played hand.
    def on_card_scored(self, context: ScoreContext, card: Card): pass

    # Trigger for card held in played hand.
    def on_card_held(self, context: ScoreContext, card: Card): pass

    # Trigger for when hand itself is scored.
    def on_hand_scored(self, context: ScoreContext): pass

    # Return how many triggers the class will have.
    def retriggers(self, context: ScoreContext, card: Card) -> int: return 0

    def held_retriggers(self, context: ScoreContext,
                        card: Card) -> int: return 0


class Joker(Modifier, ABC):
    name, cost = "", 0
    desc = ""

    def __str__(self): return self.name
    pass


class Jimbo(Joker):
    name, cost = "Jimbo", 2
    desc = "+4 Mult"

    def on_hand_scored(self, context):
        context.add_mult(4)
        return True


class WrathfulJoker(Joker):
    name, cost = "Wrathful", 5

    def on_card_scored(self, context, card):
        if card.suit == card.SPADES:
            context.add_mult(3)
            return True
        return False


class GluttonousJoker(Joker):
    name, cost = "Gluttonous", 5

    def on_card_scored(self, context, card):
        if card.suit == card.CLUBS:
            context.add_mult(3)
            return True
        return False


class LustyJoker(Joker):
    name, cost = "Lusty", 5

    def on_card_scored(self, context, card):
        if card.suit == card.HEARTS:
            context.add_mult(3)
            return True
        return False


class GreedyJoker(Joker):
    name, cost = "Greedy", 5

    def on_card_scored(self, context, card):
        if card.suit == card.DIAMONDS:
            context.add_mult(3)
            return True
        return False


class JollyJoker(Joker):
    name, cost = "Jolly J.", 3

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.Pair:
            context.add_mult(8)
            return True
        return False


class ZanyJoker(Joker):
    name, cost = "Zany J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.ThreeOfAKind:
            context.add_mult(12)
            return True
        return False


class MadJoker(Joker):
    name, cost = "Mad J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.TwoPair:
            context.add_mult(10)
            return True
        return False


class CrazyJoker(Joker):
    name, cost = "Crazy J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.Straight:
            context.add_mult(12)
            return True
        return False


class DrollJoker(Joker):
    name, cost = "Droll J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.Flush:
            context.add_mult(10)
            return True
        return False


class SlyJoker(Joker):
    name, cost = "Sly J.", 3

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.Pair:
            context.add_chips(50)
            return True
        return False


class WilyJoker(Joker):
    name, cost = "Wily J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.ThreeOfAKind:
            context.add_chips(100)
            return True
        return False


class CleverJoker(Joker):
    name, cost = "Clever J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.TwoPair:
            context.add_chips(80)
            return True
        return False


class DeviousJoker(Joker):
    name, cost = "Devious J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.Straight:
            context.add_chips(100)
            return True
        return False


class CraftyJoker(Joker):
    name, cost = "Crafty J.", 4

    def on_hand_scored(self, context):
        if context.hand_type == hand_types.Flush:
            context.add_chips(80)
            return True
        return False


class HalfJoker(Joker):
    name, cost = "Half J.", 5

    def on_hand_scored(self, context):
        if len(context.scoring_cards) <= 3:
            context.add_mult(20)
            return True
        return False


class Banner(Joker):
    name, cost = "Banner", 5

    def on_hand_scored(self, context):
        context.add_chips(30 * context.discards)
        return True


class MysticSummit(Joker):
    name, cost = "M. Summit", 5

    def on_hand_scored(self, context):
        if context.discards <= 0:
            context.add_mult(15)
            return True
        return False


class Misprint(Joker):
    name, cost = "Misprint", 4

    def on_hand_scored(self, context):
        context.add_mult(random.randint(0, 23))
        return True


class Fibonacci(Joker):
    name, cost = "Fibonacci", 8

    def on_card_scored(self, context, card):
        if card.rank in [14, 2, 3, 5, 8]:
            context.add_mult(8)
            return True
        return False


class GrosMichel(Joker):
    name, cost = "Gros Michel", 5

    def on_hand_scored(self, context):
        context.add_mult(15)
        if random.randint(1, 6) == 6:
            context.go_extinct(self)
        return True


class EvenSteven(Joker):
    name, cost = "Even Steven", 4

    def on_card_scored(self, context, card):
        # Does not include face cards, or ace (even though rank is internally 14).
        if card.rank in [10, 8, 6, 4, 2]:
            context.add_mult(4)
            return True
        return False


class OddTodd(Joker):
    name, cost = "Odd Todd", 4

    def on_card_scored(self, context, card):
        if card.rank in [14, 9, 7, 5, 3]:
            context.add_chips(31)
            return True
        return False
