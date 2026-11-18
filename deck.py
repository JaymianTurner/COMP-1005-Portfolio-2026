# Imports
import random

# Local Imports
from card import Card
# ----

# A standard card deck which starts with a complete set of playing cards.


class Deck:
    def __init__(self):
        # Start with empty list of cards
        self.cards: list[Card] = []
        # Populate deck with cards.
        # Loop through all suits, then loop through card ranks.
        # 13 cards for each suit * 4 suits = 52 cards.
        for suit in [Card.SPADES, Card.CLUBS, Card.HEARTS, Card.DIAMONDS]:
            for rank in range(2, 15):
                self.cards.append(Card(rank, suit))

        # Keep seperate list of full cards to restore to.
        self.__full_deck: list[Card] = self.cards.copy()

    def __str__(self):
        string = f"[{len(self.cards)} cards]"
        for card in self.cards:
            string += f"[{card}]"
        return string

    def shuffle(self) -> None:
        """Randomly shuffle deck."""
        random.shuffle(self.cards)

    def deal_card(self) -> Card | None:
        """Deal top card from deck"""
        # Return None if there are no cards left in deck.
        if self.cards == []:
            return None
        # Pop top card from deck
        card = self.cards.pop()
        return card

    def enhance_rand_card(self, chips, mult) -> None:
        """Enhance a random card in the deck

                :param chips: Bonus chips to add to card
                :param mult: Bonus mult to add to card
        """
        # Randomly choose card from full deck.
        card = random.choice(self.__full_deck)
        # Add bonus chips or mult
        card.bonus_chips += chips
        card.bonus_mult += mult
        # Apply change to current deck.
        self.restore()

    def restore(self) -> None:
        """Restore deck to full deck."""
        self.cards = self.__full_deck.copy()

# Hand for a round, populates from given deck.


class Hand:
    def __init__(self, deck: Deck):
        # Parameter Validation.
        if not isinstance(deck, Deck):
            raise TypeError(
                "Failed to init Hand - deck is invalid type, please use Deck.")

        self.deck = deck

        self.__cards: list[Card] = []
        self.__hand_size: int = 8

    def __str__(self):
        string = f""
        for card in self.__cards:
            string += f"{card} "
        return string

    def get_cards(self) -> list[Card]: return self.__cards
    def get_hand_size(self) -> int: return self.__hand_size

    cards = property(get_cards)
    hand_size = property(get_hand_size)

    def discard(self, index):
        """Discard selected card from hand.

                :param index: Index of card to discard.
        """
        # Validate index.
        if index < 0 or index > len(self.__cards):
            return
        # Delete discarded card.
        del self.__cards[index]
        # Fill empty card slot.
        self.fill_hand()

    def fill_hand(self):
        """Fill hand to hand size, dealing cards from deck."""
        # Loop through range of empty slots.
        for _ in range(8 - len(self.__cards)):
            # Deal card from deck.
            self.__cards.append(self.deck.deal_card())

    def sort_rank(self):
        """Sort cards in hand by rank."""
        # Sort cards by rank, reverse so that the highest ranks are listed first.
        self.__cards.sort(key=lambda x: x.rank, reverse=True)
