import pytest
from card import Card
from deck import Deck
from deck import Hand
from helper import ansi_escapes

from random import seed


class TestCard:

    def test_card_init(self):
        with pytest.raises(TypeError):
            Card('rank', 1)
        with pytest.raises(ValueError):
            Card(1, 1)
        with pytest.raises(TypeError):
            Card(2, 'suit')
        with pytest.raises(ValueError):
            Card(2, 0)

    def test_card_str(self):
        card = Card(2, 1)
        assert str(card) == "\x1b[38;2;91;110;225m2♠\x1b[39m"
        card.bonus_chips = 1
        card.bonus_mult = 1
        assert str(card) == "\x1b[38;2;91;110;225m+*2♠\x1b[39m"

    def test_card_long_name(self):
        assert Card(2, 1).long_name == "Two of Spades"

    def test_if_face_card(self):
        assert Card(2, 1).is_face_card() == False
        assert Card(11, 1).is_face_card() == True


class TestDeck:
    def test_deck_str(self):
        string = str(Deck())

        assert ansi_escapes.strip_ansi(
            string) == "[52 cards][2♠][3♠][4♠][5♠][6♠][7♠][8♠][9♠][10♠][J♠][Q♠][K♠][A♠][2♣][3♣][4♣][5♣][6♣][7♣][8♣][9♣][10♣][J♣][Q♣][K♣][A♣][2♥][3♥][4♥][5♥][6♥][7♥][8♥][9♥][10♥][J♥][Q♥][K♥][A♥][2♦][3♦][4♦][5♦][6♦][7♦][8♦][9♦][10♦][J♦][Q♦][K♦][A♦]"

    def test_deck_shuffle(self):
        seed(19)
        deck = Deck()
        deck.shuffle()
        seed()
        string = str(deck)

        assert ansi_escapes.strip_ansi(
            string) == "[52 cards][10♠][4♣][Q♥][7♥][10♣][7♠][Q♠][3♥][6♠][J♦][J♥][Q♣][K♠][5♥][3♠][6♥][2♣][7♦][K♣][9♦][3♣][A♦][5♠][8♦][K♦][10♦][8♣][5♦][2♠][3♦][4♥][10♥][4♦][6♣][9♣][2♥][2♦][8♠][5♣][A♥][J♠][K♥][7♣][Q♦][J♣][A♣][A♠][8♥][9♠][9♥][4♠][6♦]"

    def test_deck_deal_card(self):
        deck = Deck()
        assert ansi_escapes.strip_ansi(str(deck.deal_card())) == "A♦"

        deck.cards = []
        assert deck.deal_card() == None

    def test_deck_enhance_rand_card(self):
        seed(19)
        deck = Deck()
        deck.enhance_rand_card(1, 1)
        seed()
        assert deck.cards[43].bonus_mult == 1
        assert deck.cards[43].bonus_chips == 1

    def test_deck_restore(self):
        deck = Deck()
        deck.cards = []
        assert len(deck.cards) == 0
        deck.restore()
        assert len(deck.cards) == 52


@pytest.fixture
def hand():
    return Hand(Deck())


class TestHand:
    def test_hand_init(self):
        with pytest.raises(TypeError):
            Hand(9)

    def test_hand_str(self, hand):
        hand.fill_hand()
        string = str(hand)
        assert ansi_escapes.strip_ansi(string) == "A♦ K♦ Q♦ J♦ 10♦ 9♦ 8♦ 7♦ "

    def test_hand_get_cards(self, hand):
        hand.fill_hand()
        assert len(hand.get_cards()) == 8

    def test_hand_get_hand_size(self, hand):
        assert hand.hand_size == 8

    def test_hand_discard(self, hand):
        hand.fill_hand()
        assert hand.discard(999999) == None

        hand.discard(0)
        assert ansi_escapes.strip_ansi(
            str(hand)) == 'K♦ Q♦ J♦ 10♦ 9♦ 8♦ 7♦ 6♦ '

    def test_fill_hand(self, hand):
        assert len(hand.cards) == 0
        hand.fill_hand()
        string = str(hand)
        assert ansi_escapes.strip_ansi(string) == "A♦ K♦ Q♦ J♦ 10♦ 9♦ 8♦ 7♦ "

    def test_sort_rank(self, hand):
        seed(19)
        hand.deck.shuffle()
        hand.fill_hand()
        assert len(hand.cards) == 8
        hand.sort_rank()
        seed()
        assert ansi_escapes.strip_ansi(str(hand)) == 'A♠ A♣ J♣ 9♥ 9♠ 8♥ 6♦ 4♠ '
