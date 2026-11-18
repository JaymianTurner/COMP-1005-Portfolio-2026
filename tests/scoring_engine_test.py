import pytest

from player_info import PlayerInfo
from scoring.score_context import ScoreContext
from scoring.scoring_engine import ScoringEngine
from modifiers.jokers import Jimbo
from hand_types import HighCard
from card import Card


@pytest.fixture
def ctx():
    return ScoreContext(PlayerInfo(), [Card(2, 2)], [Card(2, 2)], HighCard, 1, [Jimbo(), ], 0, 0)


class TestScoringEngine:
    def test_score_hand(self, ctx):
        assert ScoringEngine.score_hand(ctx) == 35
