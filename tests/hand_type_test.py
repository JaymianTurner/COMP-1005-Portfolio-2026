import hand_types
import pytest
from card import Card


class TestHandType:

    def test_hand_type(self):
        hand_types.HighCard()
        hand_types.HandType.evaluate([])

    def test_high_card(self):
        assert hand_types.HighCard.evaluate([]) == None
        two_of_spades = Card(2, Card.SPADES)
        assert hand_types.HighCard.evaluate([two_of_spades]) == [two_of_spades]

    def test_pair(self):
        assert hand_types.Pair.evaluate([]) == None
        two_of_spades = Card(2, Card.SPADES)
        two_of_spades_2 = Card(2, Card.SPADES)
        assert hand_types.Pair.evaluate([two_of_spades, two_of_spades_2]) == [
            two_of_spades, two_of_spades_2]

    def test_two_pair(self):
        assert hand_types.TwoPair.evaluate([]) == None
        cards = [Card(3, Card.SPADES), Card(3, Card.SPADES),
                 Card(2, Card.SPADES), Card(2, Card.SPADES)]
        assert hand_types.TwoPair.evaluate(cards) == cards

    def test_three_of_a_kind(self):
        assert hand_types.ThreeOfAKind.evaluate([]) == None
        two_of_spades = Card(2, Card.SPADES)
        two_of_spades_2 = Card(2, Card.SPADES)
        two_of_spades_3 = Card(2, Card.SPADES)

        assert hand_types.ThreeOfAKind.evaluate([two_of_spades, two_of_spades_2, two_of_spades_3]) == [
            two_of_spades, two_of_spades_2, two_of_spades_3]

    def test_straight(self):
        assert hand_types.Straight.evaluate([]) == None
        cards = [Card(6, Card.SPADES), Card(5, Card.SPADES), Card(
            4, Card.SPADES), Card(3, Card.SPADES), Card(2, Card.SPADES)]
        assert hand_types.Straight.evaluate(cards) == cards

    def test_Flush(self):
        assert hand_types.Flush.evaluate([]) == None
        cards = [Card(6, Card.SPADES), Card(5, Card.SPADES), Card(
            4, Card.SPADES), Card(3, Card.SPADES), Card(2, Card.SPADES)]
        assert hand_types.Flush.evaluate(cards) == cards

    def test_straight_flush(self):
        assert hand_types.StraightFlush.evaluate([]) == None
        cards = [Card(6, Card.SPADES), Card(5, Card.SPADES), Card(
            4, Card.SPADES), Card(3, Card.SPADES), Card(2, Card.SPADES)]
        assert hand_types.StraightFlush.evaluate(cards) == cards

    def test_four_of_a_kind(self):
        assert hand_types.FourOfAKind.evaluate([]) == None
        cards = [Card(2, Card.SPADES), Card(2, Card.CLUBS),
                 Card(2, Card.HEARTS), Card(2, Card.DIAMONDS)]
        assert hand_types.FourOfAKind.evaluate(cards) == cards

    def test_full_house(self):
        assert hand_types.FullHouse.evaluate([]) == None
        cards = [Card(3, Card.SPADES), Card(3, Card.CLUBS), Card(
            2, Card.HEARTS), Card(2, Card.DIAMONDS), Card(2, Card.CLUBS)]
        assert hand_types.FullHouse.evaluate(cards) == cards
        cards = [Card(3, Card.SPADES), Card(3, Card.CLUBS), Card(
            3, Card.HEARTS), Card(2, Card.DIAMONDS), Card(2, Card.CLUBS)]
        assert hand_types.FullHouse.evaluate(cards) == cards
