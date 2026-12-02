"""Every "I should cooperate" statement of `separate.py`, with each "I should defect" that
the search left standing, and each thing a tie can do: all of it settled, or said to be open.

A triple is printed with 'model' and a model where two copies don't cooperate, which the
decider confirms; or with the boxes it needs to cooperate with CooperateBot and to defect
against DefectBot, None for one it doesn't with three, or '?' for a tableau that takes more than
30 seconds, and then how two copies are shown to cooperate, by `separate_lemmas.py`, or None.

    DECIDE_PROVABILITY=... uv run python search/separate_family.py > search/family_separate.txt"""
import itertools, os, sys
from multiprocessing import Pool
from rtableau import Decider
sys.path.insert(0, os.path.dirname(__file__))
from separate import COOPERATE, TIES, COOPERATEBOT, DEFECTBOT, bot
from separate_copy import chains, forks
from separate_lemmas import route
from find_model import find, confirmed, BOXES

FAMILY = ['□D_2 ≺ □D_1', '□¬C_2 ≺ □¬C_1', '□□D_2 ≺ □□D_1']

_d = None
def least(premises, conclusion):
    for n in (1, 2, 3):
        try:
            if _d.closed(f'({premises}) → {"□" * n}{conclusion}'):
                return n
        except TimeoutError:
            return '?'
    return None

def check(triple):
    global _d
    if _d is None:
        _d = Decider(os.environ['DECIDE_PROVABILITY'], timeout=30)
    g, d, tie = triple
    copies = f'{bot(g, d, tie)} ∧ {bot(g, d, tie, 2)}'
    for m in itertools.chain(chains(g, d), forks(g, d)):
        if _d.satisfied(f'{copies} ∧ ¬□□□C_1 ∧ ¬□□□□C_1', m):
            return (g, d, tie, 'model', m)
    m = find(g, d, tie)
    if m is not None and confirmed(_d, g, d, tie, m):
        return (g, d, tie, 'model', m)
    cb = least(f'{bot(g, d, tie)} ∧ {COOPERATEBOT}', 'C_1')
    db = least(f'{bot(g, d, tie)} ∧ {DEFECTBOT}', 'D_1')
    return (g, d, tie, cb, db, route(_d, g, d, tie))

if __name__ == '__main__':
    triples = [(g, d, tie) for d in FAMILY for g in COOPERATE for tie in TIES]
    with Pool(4) as p:
        for r in p.imap(check, triples):
            print(r, flush=True)
