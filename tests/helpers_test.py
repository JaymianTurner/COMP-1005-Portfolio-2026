import pytest
from helper import helpers
from helper import ansi_escapes
from card import Card


class TestHelpers:
    def test_group_by_rank(self):
        cards = [Card(2, 2), Card(2, 2), Card(3, 2), Card(3, 2)]
        assert helpers.group_by_rank(
            cards) == [[cards[2], cards[3]], [cards[0], cards[1]]]

    def test_group_by_suit(self):
        cards = [Card(2, 2), Card(2, 2), Card(2, 3), Card(2, 3)]
        assert helpers.group_by_suit(
            cards) == [[cards[0], cards[1]], [cards[2], cards[3]]]

    def test_is_straight(self):
        cards = [Card(14, 2), Card(2, 2), Card(3, 3), Card(4, 3), Card(5, 3)]
        assert helpers.is_straight(cards) == cards
        assert helpers.is_straight([]) == None
        assert helpers.is_straight([Card(2, 3), Card(5, 3)], 2) == None

    def test_fmt(self):
        assert helpers.fmt(1023.4454) == "1023.45"

    def test_vis_len(self):
        assert helpers.vis_len(ansi_escapes.DIM) == 0
