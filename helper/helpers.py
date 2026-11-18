# Imports
from collections import defaultdict
from re import compile

# Local Imports
from card import Card
#   ----

# A group of helper functions used throughout the project.


def group_by_rank(cards: list[Card]) -> list[list[Card]]:
    """Group cards by rank, returns a list of lists with cards of the same rank

            :param cards: List of cards to group.
    """

    # Map each rank to the list of cards that have that rank
    # defaultdict(list) creates an empty list automatically the first time a rank is seen.
    by_rank = defaultdict(list)

    # Bucket every card under its rank
    # e.g. [K♠, 5♥, K♦] -> {13: [K♠, K♦], 5: [5♥]}
    for card in cards:
        by_rank[card.rank].append(card)

    # Drop the rank keys and keep just the groups of cards
    groups = list(by_rank.values())

    # Sort the groups so the biggest come first (pairs, three-of-a-kind, etc.),
    # and break ties by rank so higher ranks come first.
    # key is (group size, rank of the group's first card)
    groups.sort(key=lambda g: (len(g), g[0].rank), reverse=True)

    # Example result: [[K♠, K♦], [5♥, 5♣], [9♠]]
    # (largest group first, then higher rank first within the same size)
    return groups


def group_by_suit(cards: list[Card]) -> list[list[Card]]:
    """Group cards by suit, returns a list of lists with cards of the same suit

                    :param cards: List of cards to group.
            """

    # Similar execution to group_by_rank.
    # Though this time, no sorting needs to be done.

    by_suit = defaultdict(list)

    # Bucket every card under its suit value.
    # e.g. [A♥, 2♥, 3♠] -> {3: [A♥, 2♥], 1: [3♠]}
    for card in cards:
        by_suit[card.suit].append(card)

    # Flatten dictionary to list.
    groups = list(by_suit.values())

    # Example result: [[A♥, 2♥], [3♠, 1♠], [5♣]]
    return groups


def is_straight(cards: list[Card], run_length: int = 5) -> list[Card] | None:
    """Evaluate if given list of cards is a straight, returns list of scoring cards.

            :param cards: List of cards to evaulate.
            :param run_length: Minimum length on consecutive cards to be considered a straight.
    """
    # Filter list to only distinct ranks, as a straight does not care if there are repeated ranks.
    # e.g. A straight affected by four fingers (run length of 4) would value the hands
    # 5, 5, 4, 3, 2 and 8, 5, 4, 3, 2 the same.
    distinct_ranks = sorted({c.rank for c in cards})

    # If the length of distinct ranks is smaller than run length,
    # then the hand can not possibly be a Straight...
    if len(distinct_ranks) < run_length:
        # ...therefore the method returns out.
        return None

    # If an Ace is within the hand...
    if 14 in distinct_ranks:
        # In Balatro, an ace can count as both a 14 or 1.
        # the best solution I can figure out for this is to simply append a "ghost" card of rank 1.
        distinct_ranks = sorted(set(distinct_ranks) | {1})

    # Try each distinct rank as a possible starting point of a straight
    # Also reverse the distinct ranks, so the highest straight is found first.
    for start in sorted(distinct_ranks, reverse=True):
        # Build the sequence of consecutive ranks beginning at 'start'
        # e.g. start=5, run_length=5 -> [5, 6, 7, 8, 9]
        run = list(range(start, start + run_length))

        # Check that every rank in this sequence is actually present in the hand.
        if all(r in distinct_ranks for r in run):
            # Convert to a set.
            wanted = set(run)

            # Ace handling: if the run includes an Ace stored as 1 (low),
            # swap it for 14 so it matches how Aces are ranked on the cards
            if 1 in wanted:
                wanted.add(14)
                wanted.discard(1)

            # Return one card for each rank in the straight
            return __pick_one_per_rank(cards, wanted)

    # Return None if straight cannot be found.
    return None


def __pick_one_per_rank(cards, ranks):
    # Collect exactly one card for each rank,
    # taking the first matching card found.
    picked = []

    # Track which ranks still need a card.
    remaining = set(ranks)

    for card in cards:
        # Only take the card if the rank is still needed.
        if card.rank in remaining:
            picked.append(card)
            # Mark the rank as filled so duplicates of it get skipped
            remaining.discard(card.rank)

    return picked


def fmt(n: int | float) -> str:
    """Format floats to strings w/ 2 decimal places."""
    return str(int(n)) if n == int(n) else f"{n:.2f}".rstrip("0")


_ANSI = compile(r"\x1b\[[0-9;]*m")


def vis_len(s: str) -> int:
    """Returns length of visible characters only, exclusing ANSI escape codes."""
    return len(_ANSI.sub("", s))
