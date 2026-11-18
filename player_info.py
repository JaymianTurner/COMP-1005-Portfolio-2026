from deck import Deck
import hand_types

from math import ceil

from scoring.score_context import ScoreContext

import modifiers.jokers as j


class PlayerInfo:
    def __init__(self):
        self.round = 1
        self.ante = 1
        self.money = 4

        self.deck = Deck()

        self.__jokers: list = []
        self.joker_max: int = 5

        self.hand_type_levels: dict[str, int] = {
            h.name: 1 for h in hand_types.HandType.__subclasses__()}

    def get_jokers(self): return self.__jokers
    jokers = property(get_jokers)

    def add_joker(self, joker):
        if len(self.__jokers) >= self.joker_max:
            return
        self.__jokers.append(joker)

    def remove_joker(self, i: int, sell=True):
        try:
            if sell:
                self.money += self.__jokers[i].cost // 2
            del self.__jokers[i]
        except:
            return

    def remove_joker_by_ref(self, joker, sell=True):
        if joker in self.__jokers:
            if sell:
                self.money += joker.cost // 2
            self.__jokers.remove(joker)

    def move_joker(self, i: int, move: int):
        if (i + move) < 0 or (i + move) > len(self.__jokers):
            return

        joker = self.__jokers.pop(i)
        self.__jokers.insert(i + move, joker)

    def next_round(self):
        self.round += 1
        self.ante = ceil(self.round / 3)

    def joker_interact(self, command: str):
        command_parts = command.split(" ")
        if command_parts[0] in ("joker", "j"):
            try:
                joker = int(command_parts[1]) - 1

                if len(command_parts) > 2:
                    if command_parts[2] in ("sell", "s"):
                        self.remove_joker(joker)

                    if command_parts[2] in ("move", "m"):
                        if not len(command_parts) > 3:
                            return
                        move_to_index = max(
                            0, min(joker + int(command_parts[3]), len(self.jokers)))
                        self.jokers.insert(
                            move_to_index, self.jokers.pop(joker))
            except:
                return


print(j.DrollJoker().on_hand_scored(
    ScoreContext(PlayerInfo(), [], [], None, 0, [], 0, 0)))
