import re
CLEAR = "\x1b[H\x1b[2J\x1b[3J"
DIM, UNDIM = "\x1b[2m", "\x1b[22m"
REVERSE, UNREVERSE = "\x1b[7m", "\x1b[27m"
BLUE, RED, GOLD, GREEN, FG = "\x1b[34m", "\x1b[31m", "\x1b[33m", "\033[32m", "\x1b[39m"


ANSI_ESCAPE = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')


def strip_ansi(text: str) -> str:
    return ANSI_ESCAPE.sub('', text)
