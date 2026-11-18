import random

import modifiers.jokers as jokers

from re import compile

from player_info import PlayerInfo

CLEAR = "\x1b[H\x1b[2J\x1b[3J"
DIM, UNDIM = "\x1b[2m", "\x1b[22m"
REVERSE, UNREVERSE = "\x1b[7m", "\x1b[27m"
BLUE, RED, GOLD, GREEN, FG = "\x1b[34m", "\x1b[31m", "\x1b[33m", "\033[32m", "\x1b[39m"
BLINK, UNBLINK = "\033[5m", "\033[25m"
_ANSI = compile(r"\x1b\[[0-9;]*m")

CARD_TYPE_RATES = {
    "joker": 20,
    "tarot": 4,
    "planet": 4
}

# Rolls for shop slots and jokers.


class ShopRNG:
    def __init__(self, joker_pool: dict[int, list] | None = None, rng=random):
        """
                :param joker_pool: Jokers available to roll, keyed by rarity. Defaults to every Joker subclass at rarity 1.
                :param rng: Random source, anything with a choice() method. Pass a seeded random.Random for repeatable rolls.
        """
        self.joker_pool: dict[int, list] = joker_pool if joker_pool is not None else {
            1: jokers.Joker.__subclasses__()
        }
        self.rng = rng

    def roll_joker(self, owned: list):
        """Generate one joker for a shop slot.
        Returns None if every joker in the pool is excluded.

                :param owned: List of owned joker names to exclude.
        """

        if not isinstance(owned, list):
            raise TypeError(
                "Failed to roll joker - owned type is invalid, please use a list.")

        # Rarity hard-coded to 1
        rarity = 1
        # Remove owned jokers from available pool of jokers.
        available = [j for j in self.joker_pool[rarity] if j.name not in owned]

        if not available:
            return None

        return self.rng.choice(available)

    def roll_shop(self, owned: list, slots: int = 3):
        """Generate jokers for a shop, with no duplicates.
        If the pool runs out the shop is simply smaller than `slots`.

                :param owned: List of owned joker names to exclude
                :param slots: Amount of joker slots being rolled.
        """
        if not isinstance(owned, list):
            raise TypeError(
                "Failed to roll shop - owned type is invalid, please use a list.")
        if not isinstance(slots, int):
            raise TypeError(
                "Failed to roll shop - slots type is invalid, please use an int.")

        rolled = []
        for _ in range(slots):
            # Let the roll_joker function know what jokers are already rolled,
            # so that duplicates do not occour.
            joker = self.roll_joker(owned + [j.name for j in rolled])
            # Pool is exhausted, rolling again can only fail again.
            if joker is None:
                break
            rolled.append(joker)

        return rolled

# Shop section of the game, allows for player to roll for and buy jokers,
# As well as enhancements.


class Shop:
    CONTINUE = ("continue", "c")
    ENHANCE = ("enhance", "e")
    REROLL = ("reroll", "r")
    BUY = ("buy", "b")

    # (chips, mult) given to deck.enhance_rand_card for each enhancement type.
    ENHANCE_AMOUNTS = {
        "mult": (0, 4),
        "chips": (30, 0),
    }

    def __init__(self, player: PlayerInfo, rng=random, shop_rng: ShopRNG | None = None):
        """
                :param player: The player shopping.
                :param rng: Random source for picking the enhancement on offer (anything with a choice() method).
                :param shop_rng: ShopRNG used to roll jokers. Defaults to a ShopRNG sharing `rng`.
        """

        if not isinstance(player, PlayerInfo):
            raise TypeError(
                "Failed to init Shop - player is invalid type, please use PlayerInfo.")

        self.player = player
        self.shop_rng = shop_rng if shop_rng is not None else ShopRNG(rng=rng)

        # Jokers currently for sale, as classes.
        self.items = []
        self.roll_items()

        # Randomly roll what enhancement is available for the shop.
        self.enhance = rng.choice(["none", "mult", "chips"])
        # Starting cost of enhancing cards.
        self.enhance_cost = 2
        # Starting cost of rerolling.
        self.reroll_cost = 3

    def roll_items(self) -> None:
        """Roll items for shop."""
        self.items = self.shop_rng.roll_shop(
            [j.name for j in self.player.jokers])

    def ui(self) -> None:
        """Display UI for shop."""
        print(CLEAR + self.render(), flush=True)

    def render(self) -> str:
        """Builds the shop screen as a string (no printing)."""
        player = self.player

        header = [
            # Round/ante display, formatted "Round 1 | Ante 1"
            f"Round {player.round} {DIM}|{UNDIM} Ante {player.ante}/8",
            rf"{GOLD} ___   _  _    ___    ___ ",
            r"/ __| | || |  / _ \  | _ \ ",
            r"\__ \ | __ | | (_) | |  _/",
            rF"|___/ |_||_|  \___/  |_|  {FG}",
            "",
            f"{BLINK}Improve your run!{UNBLINK}",
            "",
            # Round score/money display, formatted "Round Score : 𖥕0 | $0"
            f"Round Score : 𖥕 0 {DIM}|{UNDIM} ${player.money}",
            "",
            self._joker_row(),
        ]

        items = " ".join(
            f"[(${item.cost}) {item.name}]" for item in self.items)

        lines = [
            "",
            f"{DIM}(Reroll : ${self.reroll_cost}) Cards :{UNDIM}",
            items,
            "",
            self._enhance_line(),
            "",
            "",
            "",
            f"{DIM}(Hint: purchase using 'buy N', enhance card using 'enhance'/'e', continue to next round using 'continue'/'c'){UNDIM}",
        ]

        return "\n".join(header + lines)

    def _joker_row(self) -> str:
        """Joker display, formatted "Jokers : [] [] [] [] [] (0/5)"."""
        player = self.player

        slots = [f"[{str(j)}]" for j in player.jokers]
        # Fill list until joker max to display empty joker slots.
        slots += ["[]"] * (player.joker_max - len(slots))

        return f"Jokers : {' '.join(slots)} {DIM}({len(player.jokers)}/{player.joker_max}){UNDIM}"

    def _enhance_line(self) -> str:
        if self.enhance == "none":
            return ""

        chips, mult = self.ENHANCE_AMOUNTS[self.enhance]
        amount = mult if self.enhance == "mult" else chips
        return f"(${self.enhance_cost}) Enhance {self.enhance} of random playing card (+{amount})"

    def start(self):
        """Start Shop"""
        self.player.deck.restore()
        self.shop_loop()

    def shop_loop(self):
        """CLI Input loop for shop."""
        while True:
            self.ui()
            # Wait for player to input command, leave once told to.
            if self.command(input("- ")):
                return

    def command(self, command: str) -> bool:
        """Runs a shop command. Returns True if the player is leaving the shop."""
        # Check for joker interactions with command.
        self.player.joker_interact(command)

        parts = command.split()
        if not parts:
            return False

        name, args = parts[0], parts[1:]

        if name in self.CONTINUE:
            return True
        elif name in self.ENHANCE:
            self.enhance_card()
        elif name in self.REROLL:
            self.reroll()
        elif name in self.BUY:
            self._cmd_buy(args)

        return False

    def _cmd_buy(self, args: list[str]) -> bool:
        """Parses the 1-based item number from a buy command."""
        if not args:
            return False
        try:
            n = int(args[0])
        except ValueError:
            return False
        return self.buy_item(n - 1)

    def enhance_card(self) -> bool:
        """Pay to enhance a random playing card with whatever enhancement is on offer."""
        if self.enhance == "none":
            return False
        # Cannot afford.
        if self.player.money < self.enhance_cost:
            return False

        self.player.money -= self.enhance_cost

        # Add chips or mult depending on enhance type.
        chips, mult = self.ENHANCE_AMOUNTS[self.enhance]
        self.player.deck.enhance_rand_card(chips, mult)

        # Add cost to next enhancement.
        self.enhance_cost += 1
        return True

    def reroll(self) -> bool:
        """Pay to roll a new set of jokers."""
        # Cannot afford.
        if self.player.money < self.reroll_cost:
            return False

        self.player.money -= self.reroll_cost
        self.roll_items()

        # Add cost to next reroll.
        self.reroll_cost += 1
        return True

    def buy_item(self, index: int) -> bool:
        """Buy the joker in shop slot `index` (0-based)."""
        player = self.player

        if not 0 <= index < len(self.items):
            return False

        item = self.items[index]

        # Cannot afford.
        if player.money < item.cost:
            return False
        # No room for another joker.
        if len(player.jokers) >= player.joker_max:
            return False

        player.money -= item.cost
        # Add joker to player
        player.jokers.append(item())
        # Remove from shop.
        del self.items[index]
        return True
