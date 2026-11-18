import pytest
from player_info import PlayerInfo
from modifiers.jokers import Jimbo


@pytest.fixture
def player():
    return PlayerInfo()


class TestPlayerInfo:
    def test_get_jokers(self, player):
        assert len(player.jokers) == 0
        player.add_joker(Jimbo())
        assert len(player.jokers) == 1

    def test_add_joker(self, player):
        assert len(player.jokers) == 0
        joker = Jimbo()
        player.add_joker(joker)
        assert player.jokers == [joker]

    def test_remove_joker(self, player):
        joker = Jimbo()
        player.add_joker(joker)
        assert player.jokers == [joker]
        player.remove_joker(0)
        assert player.jokers == []
        assert player.money == 5
        player.remove_joker(0)

    def test_remove_joker_by_ref(self, player):
        joker = Jimbo()
        player.add_joker(joker)
        assert player.jokers == [joker]
        player.remove_joker_by_ref(joker)
        assert player.jokers == []
        assert player.money == 5

    def test_move_joker(self, player):
        jimbo_1 = Jimbo()
        jimbo_2 = Jimbo()
        player.add_joker(jimbo_1)
        player.add_joker(jimbo_2)
        player.move_joker(0, 1)
        assert player.jokers == [jimbo_2, jimbo_1]

    def test_next_round(self, player):
        assert player.round == 1
        assert player.ante == 1
        player.next_round()
        assert player.round == 2
        assert player.ante == 1
        player.next_round()
        player.next_round()
        assert player.round == 4
        assert player.ante == 2

    def test_joker_interact(self, player):
        player.add_joker(Jimbo)
        player.joker_interact("j 1 sell")
        assert player.jokers == []

        jimbo_1 = Jimbo()
        jimbo_2 = Jimbo()
        player.add_joker(jimbo_1)
        player.add_joker(jimbo_2)
        player.joker_interact("j 1 move 1")
        assert player.jokers == [jimbo_2, jimbo_1]
        assert player.joker_interact("j number") == None
