class Card:
    # Colours of card suits.
    SUIT_COL = {
        1: "\x1b[38;2;91;110;225m",  # r91 g110 b225
        2: "\x1b[38;2;55;120;57m",  # r55 g55 b57
        3: "\x1b[38;2;244;23;83m",  # r244 g23 b83
        4: "\x1b[38;2;240;89;37m"  # r240 g89 b37
    }
    # Colour reset.
    FG = "\x1b[39m"

    # Suit values.
    SPADES, CLUBS, HEARTS, DIAMONDS = 1, 2, 3, 4

    # Convert numeric values of card's rank to string.
    RANK_NAME: dict[int, str] = {
        11: "J", 12: "Q", 13: "K", 14: "A",
    }

    # Long-form rank names.
    RANK_NAME_LONG: dict[int, str] = {
        2: "Two", 3: "Three", 4: "Four",
        5: "Five", 6: "Six", 7: "Seven", 8: "Eight",
        9: "Nine", 10: "Ten", 11: "Jack", 12: "Queen",
        13: "King", 14: "Ace"
    }

    # Convert numeric values of card's suit to string.
    SUIT_NAME: dict[int, str] = {
        1: "♠", 2: "♣",  # Black suites
        3: "♥", 4: "♦"  # Red suites
    }

    # Long-form suit names.
    SUIT_NAME_LONG: dict[int, str] = {
        1: "Spades", 2: "Clubs",  # Black suites
        3: "Hearts", 4: "Diamonds"  # Red suites
    }

    def __init__(self, rank: int, suit: int):

        # Parameter validation
        if not isinstance(rank, int):
            raise TypeError(
                "Failed to init Card - Rank type invalid, please use an int.")
        if rank not in range(2, 15):
            raise ValueError(
                "Failed to init Card - Rank value invalid, please use 2-14.")
        if not isinstance(suit, int):
            raise TypeError(
                "Failed to init Card - Suit type invalid, please use an int.")
        if suit not in [1, 2, 3, 4]:
            raise ValueError(
                "Failed to init Card - Suit value invalid, please use 1-4.")

        self.rank = rank
        self.suit = suit

        # Cards ranked 1-10 base chips are the same as their rank.
        # All face cards (ranks 11-13) have 10 base chips.
        self.base_chips = rank if rank < 11 else 10
        # Aces have 11 base chips.
        if rank == 14:
            self.base_chips == 11

        # Bonus chips/mult added via enhancements.
        self.bonus_chips = 0
        self.bonus_mult = 0

    def __str__(self):
        # Face cards and aces have letters for their ranks instead of numbers,
        # so if the cards rank is above 10, use the RANK_NAME dict.
        rank_name = self.rank if self.rank < 11 else self.RANK_NAME[self.rank]
        # Symbols to show if a card has been enhanced, with a "+" for bonus chips,
        # and a "*" for bonus mult.
        bonus_chips_icon, bonus_mult_icon = "+" if self.bonus_chips > 0 else "", "*" if self.bonus_mult > 0 else ""
        # return string with card rank and suit, plus enhancement symbols, all with suit's colour.
        return f"{self.SUIT_COL[self.suit]}{bonus_chips_icon}{bonus_mult_icon}{rank_name}{self.SUIT_NAME[self.suit]}{self.FG}"

    # Return long name of card, e.g. card with rank 10, suit 3 = "Ten of Hearts"
    def get_long_name(self) -> str:
        return f"{self.RANK_NAME_LONG[self.rank]} of {self.SUIT_NAME_LONG[self.suit]}"
    long_name = property(get_long_name)

    def is_face_card(self) -> bool:
        """Returns true if card is a face card (Jack, Queen, King)."""
        return (self.rank > 10 and self.rank < 14)
