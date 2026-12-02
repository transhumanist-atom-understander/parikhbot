"""Self-play for the pairs of the wider search: first countermodels written by hand, the chains
where nobody cooperates, with each order of □¬X, □¬Y, □□¬X, □□¬Y at the top world; then, for a
pair that none of them refutes, the tableau for  □ⁿ(the search finds C), n ≤ 3, each with
a timeout in seconds.

    DECIDE_PROVABILITY=... uv run python search/selfplay.py search/hits_wide.txt 120 > search/selfplay_wide.txt"""
import ast, itertools, json, os, sys
from multiprocessing import Pool
from rtableau import Decider
sys.path.insert(0, os.path.dirname(__file__))
from wide import bot, co

TOP = ['□¬X', '□¬Y', '□□¬X', '□□¬Y']
def weak_orders(items):
    """Every way to witness `items` in some order, some of them together."""
    if not items:
        yield []
        return
    for r in range(1, len(items) + 1):
        for first in itertools.combinations(items, r):
            rest = [i for i in items if i not in first]
            for tail in weak_orders(rest):
                yield [list(first)] + tail

def ordered_chain(n, order):
    m = '{}'
    for i in range(n):
        top = f', order := {json.dumps(order, ensure_ascii=False)}' if i == n - 1 else ''
        m = f'{{ sees := [{m}]{top} }}'
    return m
MODELS = [(o, ordered_chain(6, o)) for o in weak_orders(TOP)]

T = int(sys.argv[2])
def check(r):
    C, D, cb, db = r
    both = f'{bot(C, D)} ∧ {bot(C, D, "Y", "X")}'
    with Decider(os.environ['DECIDE_PROVABILITY'], timeout=T) as d:
        for o, m in MODELS:
            if d.satisfied(f'{both} ∧ ¬X ∧ □¬X', m):
                return (C, D, cb, db, 'refuted', o)
        for n in (1, 2, 3):
            try:
                if d.closed(f'({both}) → {"□" * n}{co(C, D)}'):
                    return (C, D, cb, db, 'cooperates', n)
            except TimeoutError:
                return (C, D, cb, db, 'undecided', n)
        return (C, D, cb, db, 'fails', None)

if __name__ == '__main__':
    rs = [ast.literal_eval(l) for l in open(sys.argv[1])]
    with Pool(4) as p:
        for r in p.imap_unordered(check, rs):
            print(r, flush=True)
