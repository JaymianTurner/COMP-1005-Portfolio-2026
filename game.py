from re import compile

from player_info import PlayerInfo
from round import Round
from blind import Blind
from shop import Shop

CLEAR = "\x1b[H\x1b[2J\x1b[3J"
DIM, UNDIM = "\x1b[2m", "\x1b[22m"
REVERSE, UNREVERSE = "\x1b[7m", "\x1b[27m"
BLUE, RED, GOLD, GREEN, FG = "\x1b[34m", "\x1b[31m", "\x1b[33m", "\033[32m", "\x1b[39m"
BLINK, UNBLINK = "\033[5m", "\033[25m"
_ANSI = compile(r"\x1b\[[0-9;]*m")

blinds: list[Blind] = [
    Blind("Small Blind", "1x Base Requirement", 3, 1),
    Blind("Big Blind", "1.5x Base Requirement", 4, 1.5),
    Blind("Big(ger) Blind", "Be glad it isn't The Plant... 2x Base Requirement", 5, 2)
]

ante_requirements: dict[int, int] = {
    1: 300,
    2: 800,
    3: 2800,
    4: 6000,
    5: 11000,
    6: 20000,
    7: 35000,
    8: 50000
}


class Game:
    def __init__(self):
        self.player_info = PlayerInfo()

    def start(self):
        """Start Game."""
        # Loop through 8 Antes.
        for _ in range(8):
            # Loop through blinds.
            for blind in blinds:
                # First, display transition UI.
                self.round_transition_ui()
                # Then, start round.
                round = Round(self, self.player_info, blind)
                # Exit out if game over.
                if round.start() == False:
                    return
                # Start shop once round is completed.
                shop = Shop(self.player_info)
                shop.start()
                # Update player info, ready for next round.
                self.player_info.next_round()

    def round_transition_ui(self, no_inp=False):
        """Display Round Transition UI."""
        # Calculate progress through ante given current round.
        progress_through_ante = (self.player_info.round - 1) % 3

        # Titles for blind.
        blind_titles = []
        # Populate blind_titles array.
        for i, blind in enumerate(blinds):
            # Highlight title if it is the entering blind.
            blind_titles.append(
                f"{BLINK}>{REVERSE}{blind.name}{UNBLINK}{UNREVERSE}" if progress_through_ante == i else f" {blind.name}")

        # Lines to display for UI.
        lines = [
            str(progress_through_ante),
            f" -- ANTE {self.player_info.ante} | ROUND {self.player_info.round} --",
            "",
            blind_titles[0],
            f"{DIM} {blinds[0].desc}",
            f" Score at least : 𖥕 {int(ante_requirements[self.player_info.ante] * blinds[0].requirement_multiplier)} | Reward : {"$" * blinds[0].reward}{UNDIM}",
            "",
            blind_titles[1],
            f"{DIM} {blinds[1].desc}",
            f" Score at least : 𖥕 {int(ante_requirements[self.player_info.ante] * blinds[1].requirement_multiplier)} | Reward : {"$" * blinds[1].reward}{UNDIM}",
            "",
            blind_titles[2],
            f"{DIM} {blinds[2].desc}",
            f" Score at least : 𖥕 {int(ante_requirements[self.player_info.ante] * blinds[2].requirement_multiplier)} | Reward : {"$" * blinds[2].reward}{UNDIM}",
            "",
            f"{DIM}(press enter to progress){UNDIM}",
            ""
        ]

        # Print lines
        print(CLEAR + "\n".join(lines))
        # Wait for player input.
        if not no_inp:
            input("")


if __name__ == "__main__":
    game = Game()
    game.start()
