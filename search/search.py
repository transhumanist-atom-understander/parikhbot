"""Search for simultaneous-search bots  X ↔ □C ≺ □D  that
  - find C against CooperateBot:  premises → □(□C ≺ □D),
  - find D against DefectBot in PA+k for some k ≤ 2:  premises → □(¬□ᵏ⊥ → □D ≺ □C).
C and D range over the formulas of `wide.py`. A pair that passes is printed as
(C, D, 1, k), for `selfplay.py` to try against a copy of itself.

    DECIDE_PROVABILITY=... uv run python search/search.py > search/hits_strict.txt"""
import os, sys
from multiprocessing import Pool
from rtableau import Decider
sys.path.insert(0, os.path.dirname(__file__))
from wide import FORMS, bot, co, de

CONSISTENT = ['', '¬□⊥ → ', '¬□□⊥ → ']

_d = None
def closed(sentence):
    """Whether the tableau closes, or None if it takes more than two seconds."""
    global _d
    if _d is None:
        _d = Decider(os.environ['DECIDE_PROVABILITY'], timeout=2)
    try:
        return _d.closed(sentence)
    except TimeoutError:
        return None

def check(pair):
    C, D = pair
    if not closed(f'({bot(C, D)} ∧ ⊡Y) → □{co(C, D)}'):
        return None
    for k, consistent in enumerate(CONSISTENT):
        if closed(f'({bot(C, D)} ∧ ⊡¬Y) → □({consistent}{de(C, D)})'):
            return (C, D, 1, k)
    return None

if __name__ == '__main__':
    pairs = [(C, D) for C in FORMS for D in FORMS if C != D]
    with Pool(4) as p:
        for r in p.imap_unordered(check, pairs, chunksize=50):
            if r:
                print(r, flush=True)
