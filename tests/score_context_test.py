import pytest
from scoring.score_context import ScoreEvent
from scoring.score_context import ScoreContext
from player_info import PlayerInfo


@pytest.fixture
def ctx():
    return ScoreContext(PlayerInfo(), [], [], None, 1, [], 0, 0, TestScoreContext.on_event_dummy)


class TestScoreContext:

    def on_event_dummy(self, score_event: ScoreEvent):
        pass

    def test_emit(self, ctx):
        ctx.emit("foo")

    def test_add_chips(self, ctx):
        assert ctx.chips == 0
        ctx.add_chips(10)
        assert ctx.chips == 10

    def test_add_mult(self, ctx):
        assert ctx.mult == 0
        ctx.add_mult(10)
        assert ctx.mult == 10

    def test_add_x_mult(self, ctx):
        assert ctx.mult == 0
        ctx.add_mult(10)
        ctx.x_mult(2)
        assert ctx.mult == 20

    def test_add_money(self, ctx):
        assert ctx.money == 0
        ctx.add_money(10)
        assert ctx.money == 10
