from scoring.score_context import ScoreContext
from card import Card


class ScoringEngine:
    """Engine for scoring played hands."""
    @staticmethod
    def score_hand(ctx: ScoreContext) -> int:
        """Score a played hand.

                ScoreContext : Context of played hand and surrounding game state.

                Returns : Final score of hand in chips.
        """

        # Reset context source.
        ctx.source = None

        # Trigger scoring cards in hand
        for card in ctx.scoring_cards:
            ScoringEngine.__trigger(
                ctx, card, ScoringEngine.__score_card, "retriggers")

        for card in ctx.held_cards:
            ScoringEngine.__trigger(
                ctx, card, ScoringEngine.__hold_card, "held_retriggers")

        for j in ctx.jokers:
            ctx.source = j
            j.on_hand_scored(ctx)

        ctx.source = None
        return int(ctx.chips * ctx.mult)

    @staticmethod
    def __trigger(ctx, card, effect, retrigger_method: str) -> None:

        # Calculate retriggers for card given the retrigger method.
        retriggers = []
        for j in ctx.jokers:
            retriggers += [j] * getattr(j, retrigger_method, 0)(ctx, card)

        # Score card.
        # Function used for scoring depends on effect parameter,
        # Typically either __score_card() for scoring cards,
        # or __hold_card() for cards held in hand.
        effect(ctx, card)

    @staticmethod
    def __score_card(ctx: ScoreContext, card: Card) -> None:

        # Add base chips of card.
        ctx.source = card
        ctx.add_chips(card.base_chips)

        # Add bonus chips/mult if the card has any.
        if card.bonus_chips > 0:
            ctx.add_chips(card.bonus_chips)
        if card.bonus_mult > 0:
            ctx.add_mult(card.bonus_mult)

        # Send on_card_scored() signal to all jokers.
        for j in ctx.jokers:
            ctx.source = j
            j.on_card_scored(ctx, card)

    @staticmethod
    def __hold_card(ctx: ScoreContext, card) -> None:
        # Cards held in hand do not do anything by themselves.
        # Though, they can affect some jokers.
        for j in ctx.jokers:
            # Send on_card_held() signal to joker.
            ctx.source = j
            j.on_card_held(ctx, card)
