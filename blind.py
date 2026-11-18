class Blind:
    """Ante Blinds, each hold name, description, money reward, and chip requirement multiplier."""

    def __init__(self, name, desc, reward, req_mult):
        self.name = name
        self.desc = desc
        self.reward = reward

        self.requirement_multiplier = req_mult
