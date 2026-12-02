"""The triples that `separate.py` printed, against a copy: models written by hand where nobody
cooperates three worlds down, tried one after another.

  - Chains where both defect everywhere, or nothing is ever found, with each order at the top
    world of the boxed formulas that "I should defect" compares, mine and my opponent's.
  - Forks under three worlds: down one branch, of two worlds, my opponent cooperates and I
    don't, and down the other it is the other way around, with each order of the two
    statements at the first world of a branch, and of what "I should defect" compares at the
    second.

A triple is printed with the first model that refutes it, or with None if none does: then it
is still to be settled, by lemmas.

    DECIDE_PROVABILITY=... uv run python search/separate_copy.py search/hits_separate.txt > search/copy_separate.txt"""
import ast, itertools, json, os, re, sys
from multiprocessing import Pool
from rtableau import Decider
sys.path.insert(0, os.path.dirname(__file__))
from separate import bot, swap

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

def compared(d):
    """The boxed formulas that `d` compares, and those its opponent's does, if it is a comparison."""
    sides = re.split(' [≺≼] ', d) if re.search('[≺≼]', d) else []
    out = []
    for s in sides + [swap(s) for s in sides]:
        if s not in out:
            out.append(s)
    return out

def term(letters='', sees='', order=None):
    fields = []
    if letters: fields.append(f'letters := {json.dumps(letters)}')
    if sees: fields.append(f'sees := [{sees}]')
    if order: fields.append(f'order := {json.dumps(order, ensure_ascii=False)}')
    return '{ ' + ', '.join(fields) + ' }'

def chains(g, d):
    for letters in (['D_1', 'D_2'], []):
        for order in weak_orders(compared(d)):
            m = term(letters)
            for i in range(6):
                m = term(letters, m, order if i == 5 else None)
            yield m

def forks(g, d):
    statements = [f'□({g})', f'□({d})']
    for mine in ([], ['D_1']):
        for first in weak_orders(statements):
            for second in weak_orders(compared(d)):
                def branch(sw):
                    f = (lambda x: swap(x)) if sw else (lambda x: x)
                    letters = [f(l) for l in ['C_2'] + mine]
                    leaf = term(letters, order=[[f(x) for x in tier] for tier in second])
                    return term(letters, leaf, [[f(x) for x in tier] for tier in first])
                m = term(sees=f'{branch(False)}, {branch(True)}')
                for _ in range(3):
                    m = term(sees=m)
                yield m

_d = None
def check(r):
    global _d
    if _d is None:
        _d = Decider(os.environ['DECIDE_PROVABILITY'], timeout=10)
    g, d, tie, cb, db = r
    copies = f'{bot(g, d, tie)} ∧ {bot(g, d, tie, 2)}'
    for m in itertools.chain(chains(g, d), forks(g, d)):
        if _d.satisfied(f'{copies} ∧ ¬□□□C_1 ∧ ¬□□□□C_1', m):
            return r + (m,)
    return r + (None,)

if __name__ == '__main__':
    rs = [ast.literal_eval(l) for l in open(sys.argv[1])]
    with Pool(4) as p:
        for r in p.imap(check, rs):
            print(r, flush=True)
