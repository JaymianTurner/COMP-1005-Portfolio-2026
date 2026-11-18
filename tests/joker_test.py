from round import Round
from game import Game
from player_info import PlayerInfo
from blind import Blind
from scoring.score_context import ScoreEvent
from scoring.score_context import ScoreContext
import modifiers.jokers as m
import hand_types
from card import Card

from random import seed

import pytest


@pytest.fixture
def blank_score_context() -> ScoreContext:
    return ScoreContext(PlayerInfo(), [], [], None, 0, [], 0, 0)


@pytest.fixture
def pair_score_context():
    return ScoreContext(PlayerInfo(), [], [], hand_types.Pair, 0, [], 0, 0)


@pytest.fixture
def two_pair_score_context():
    return ScoreContext(PlayerInfo(), [], [], hand_types.TwoPair, 0, [], 0, 0)


@pytest.fixture
def three_of_a_kind_score_context():
    return ScoreContext(PlayerInfo(), [], [], hand_types.ThreeOfAKind, 0, [], 0, 0)


@pytest.fixture
def straight_score_context():
    return ScoreContext(PlayerInfo(), [], [], hand_types.Straight, 0, [], 0, 0)


@pytest.fixture
def flush_score_context():
    return ScoreContext(PlayerInfo(), [], [], hand_types.Flush, 0, [], 0, 0)


@pytest.fixture
def full_hand_score_context():
    return ScoreContext(PlayerInfo(), [Card(2, Card.SPADES)] * 5, [], None, 0, [], 0, 0)


@pytest.fixture
def full_hands_discards_score_context():
    return ScoreContext(PlayerInfo(), [], [], None, 0, [], 3, 3)


class TestJokers:

    def test_joker(self):
        joker = m.Jimbo()
        assert joker.name == "Jimbo"
        assert joker.cost == 2
        assert joker.desc == "+4 Mult"

    def test_jimbo(self, blank_score_context):
        assert m.Jimbo().on_hand_scored(blank_score_context) == True

    def test_wrathful_joker(self, blank_score_context):
        assert m.WrathfulJoker().on_card_scored(
            blank_score_context, Card(2, Card.CLUBS)) == False
        assert m.WrathfulJoker().on_card_scored(
            blank_score_context, Card(2, Card.SPADES)) == True

    def test_gluttonous_joker(self, blank_score_context):
        assert m.GluttonousJoker().on_card_scored(
            blank_score_context, Card(2, Card.SPADES)) == False
        assert m.GluttonousJoker().on_card_scored(
            blank_score_context, Card(2, Card.CLUBS)) == True

    def test_lusty_joker(self, blank_score_context):
        assert m.LustyJoker().on_card_scored(
            blank_score_context, Card(2, Card.CLUBS)) == False
        assert m.LustyJoker().on_card_scored(
            blank_score_context, Card(2, Card.HEARTS)) == True

    def test_greedy_joker(self, blank_score_context):
        assert m.GreedyJoker().on_card_scored(
            blank_score_context, Card(2, Card.SPADES)) == False
        assert m.GreedyJoker().on_card_scored(
            blank_score_context, Card(2, Card.DIAMONDS)) == True

    def test_jolly_joker(self, blank_score_context, pair_score_context):
        assert m.JollyJoker().on_hand_scored(pair_score_context) == True
        assert m.JollyJoker().on_hand_scored(blank_score_context) == False

    def test_zany_joker(self, blank_score_context, three_of_a_kind_score_context):
        assert m.ZanyJoker().on_hand_scored(three_of_a_kind_score_context) == True
        assert m.ZanyJoker().on_hand_scored(blank_score_context) == False

    def test_mad_joker(self, blank_score_context, two_pair_score_context):
        assert m.MadJoker().on_hand_scored(two_pair_score_context) == True
        assert m.MadJoker().on_hand_scored(blank_score_context) == False

    def test_crazy_joker(self, blank_score_context, straight_score_context):
        assert m.CrazyJoker().on_hand_scored(straight_score_context) == True
        assert m.CrazyJoker().on_hand_scored(blank_score_context) == False

    def test_droll_joker(self, blank_score_context, flush_score_context):
        assert m.DrollJoker().on_hand_scored(flush_score_context) == True
        assert m.DrollJoker().on_hand_scored(blank_score_context) == False

    def test_sly_joker(self, blank_score_context, pair_score_context):
        assert m.SlyJoker().on_hand_scored(pair_score_context) == True
        assert m.SlyJoker().on_hand_scored(blank_score_context) == False

    def test_wily_joker(self, blank_score_context, three_of_a_kind_score_context):
        assert m.WilyJoker().on_hand_scored(three_of_a_kind_score_context) == True
        assert m.WilyJoker().on_hand_scored(blank_score_context) == False

    def test_clever_joker(self, blank_score_context, two_pair_score_context):
        assert m.CleverJoker().on_hand_scored(two_pair_score_context) == True
        assert m.CleverJoker().on_hand_scored(blank_score_context) == False

    def test_devious_joker(self, blank_score_context, straight_score_context):
        assert m.DeviousJoker().on_hand_scored(straight_score_context) == True
        assert m.DeviousJoker().on_hand_scored(blank_score_context) == False

    def test_crafty_joker(self, blank_score_context, flush_score_context):
        assert m.CraftyJoker().on_hand_scored(flush_score_context) == True
        assert m.CraftyJoker().on_hand_scored(blank_score_context) == False

    def test_half_joker(self, blank_score_context, full_hand_score_context):
        assert m.HalfJoker().on_hand_scored(blank_score_context) == True
        assert m.HalfJoker().on_hand_scored(full_hand_score_context) == False

    def test_banner_joker(self, blank_score_context):
        assert m.Banner().on_hand_scored(blank_score_context) == True

    def test_mystic_summit(self, blank_score_context, full_hands_discards_score_context):
        assert m.MysticSummit().on_hand_scored(blank_score_context) == True
        assert m.MysticSummit().on_hand_scored(
            full_hands_discards_score_context) == False

    def test_misprint_joker(self, blank_score_context):
        assert m.Misprint().on_hand_scored(blank_score_context) == True

    def test_fib_joker(self, blank_score_context):
        assert m.Fibonacci().on_card_scored(
            blank_score_context, Card(4, Card.CLUBS)) == False
        assert m.Fibonacci().on_card_scored(
            blank_score_context, Card(2, Card.CLUBS)) == True

    def test_gros_michel_joker(self, blank_score_context):
        # Ensure that goddarn banana goes extinct.
        seed(19)
        assert m.GrosMichel().on_hand_scored(blank_score_context) == True
        seed()

    def test_even_steven_joker(self, blank_score_context):
        assert m.EvenSteven().on_card_scored(
            blank_score_context, Card(3, Card.CLUBS)) == False
        assert m.EvenSteven().on_card_scored(
            blank_score_context, Card(2, Card.CLUBS)) == True

    def test_odd_todd_joker(self, blank_score_context):
        assert m.OddTodd().on_card_scored(blank_score_context, Card(2, Card.CLUBS)) == False
        assert m.OddTodd().on_card_scored(blank_score_context, Card(3, Card.CLUBS)) == True
