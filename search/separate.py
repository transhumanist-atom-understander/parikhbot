"""Search for simultaneous-search bots with separate sentences for cooperating and defecting:

    C_1 ↔ □γ ≺ □δ        D_1 ↔ □δ ≺ □γ

γ is "I should cooperate" and δ is "I should defect", in C_1, D_1 (me) and C_2, D_2 (my
opponent), and one of the two ≺ is ≼ if a tie cooperates or defects. γ is, or begins with, my
opponent's cooperation, and δ its defection: see `statements`. A triple (γ, δ, tie)
is printed, with the boxes each conclusion needed, if

  - against CooperateBot it cooperates:  premises → □ⁿC_1  for some n ≤ 3,
  - against DefectBot it defects:        premises → □ⁿD_1  for some n ≤ 3,
  - against a copy, none of three models written by hand has nobody cooperating: the chains
    where both defect everywhere, where nothing is ever found, and where both defect at the
    last world only.

The tableaux are slow, so first come models written by hand that refute most triples: against
CooperateBot and DefectBot, the chains where it finds nothing, or the wrong statement. A tableau
has a second, so a triple whose tableaux are large is missed.

The tableau for two copies is too large, so what is printed is still to be settled against a copy.

    DECIDE_PROVABILITY=... uv run python search/separate.py > search/hits_separate.txt"""
import os, sys
from multiprocessing import Pool
from rtableau import Decider

LETTERS = ['C_1', 'D_1', 'C_2', 'D_2']
SIDES = LETTERS + [f'¬{a}' for a in LETTERS] + [f'□{a}' for a in LETTERS] + ['⊥']

def statements(mine, yours):
    """What "I should cooperate" ranges over, with `mine` C and `yours` D, and "I should defect",
    with them traded: that my opponent does it, with up to two boxes, or doesn't do the other,
    with up to one, and each comparison that has one of those, with at most one box, first."""
    first = [f'{mine}_2', f'□{mine}_2', f'¬{yours}_2']
    plain = first + [f'□□{mine}_2', f'□¬{yours}_2']
    return plain + [f'□{a} {op} □{b}' for a in first for b in SIDES if a != b for op in '≺≼']

COOPERATE = statements('C', 'D')
DEFECT = statements('D', 'C')
TIES = {'nothing': ('≺', '≺'), 'cooperate': ('≼', '≺'), 'defect': ('≺', '≼')}

def swap(f):
    return f.replace('_1', '\0').replace('_2', '_1').replace('\0', '_2')

def bot(g, d, tie, i=1):
    if i == 2:
        g, d = swap(g), swap(d)
    c, dd = TIES[tie]
    return f'⊡(C_{i} ↔ □({g}) {c} □({d})) ∧ ⊡(D_{i} ↔ □({d}) {dd} □({g}))'

COOPERATEBOT = '⊡C_2 ∧ ⊡¬D_2'
DEFECTBOT = '⊡D_2 ∧ ⊡¬C_2'

def chain(n, letters='', last=''):
    m = f'{{ {last} }}' if last else f'{{ {letters} }}'
    for _ in range(n):
        m = f'{{ {letters}{", " if letters else ""}sees := [{m}] }}'
    return m

# Chains where my opponent is CooperateBot, or DefectBot, and I find nothing, or the wrong statement.
AGAINST_COOPERATEBOT = [chain(6, 'letters := ["C_2"]'), chain(6, 'letters := ["C_2", "D_1"]')]
AGAINST_DEFECTBOT = [chain(6, 'letters := ["D_2"]'), chain(6, 'letters := ["D_2", "C_1"]')]
# Chains of two copies: both defect everywhere, and nothing is ever found.
COPIES = [chain(6, 'letters := ["D_1", "D_2"]'), chain(6)]
NAMED = dict(cb0=AGAINST_COOPERATEBOT[0], cb1=AGAINST_COOPERATEBOT[1], db0=AGAINST_DEFECTBOT[0],
             db1=AGAINST_DEFECTBOT[1], copies0=COPIES[0], copies1=COPIES[1])

_d = None
def decider():
    """A `Decider` where the models that don't depend on the triple are defined, by name: Lean
    takes longer to read a model than to say what holds in it."""
    global _d
    if _d is None:
        _d = Decider(os.environ['DECIDE_PROVABILITY'], timeout=1)
        for name, m in NAMED.items():
            _d._library = _d._run(f'def {name} : Tableau.Model := {m}', _d._library).env
    return _d

def least(premises, conclusion):
    """The least n ≤ 3 with  premises → □ⁿ conclusion  a theorem; None if there is none, or on a timeout."""
    for n in (1, 2, 3):
        try:
            if decider().closed(f'({premises}) → {"□" * n}{conclusion}'):
                return n
        except TimeoutError:
            return None
    return None

def check(triple):
    g, d, tie = triple
    sat = decider().satisfied
    copies = f'{bot(g, d, tie)} ∧ {bot(g, d, tie, 2)} ∧ ¬□□□C_1'
    last = chain(6, last=f'letters := ["D_1", "D_2"], order := [["□({d})", "□({swap(d)})"]]')
    if sat(copies, 'copies0') or sat(copies, 'copies1'):
        return None
    cooperatebot = f'{bot(g, d, tie)} ∧ {COOPERATEBOT}'
    if sat(f'{cooperatebot} ∧ ¬□□□C_1', 'cb0') or sat(f'{cooperatebot} ∧ ¬□□□C_1', 'cb1'):
        return None
    defectbot = f'{bot(g, d, tie)} ∧ {DEFECTBOT}'
    if sat(f'{defectbot} ∧ ¬□□□D_1', 'db0') or sat(f'{defectbot} ∧ ¬□□□D_1', 'db1'):
        return None
    if sat(copies, last):
        return None
    cb = least(cooperatebot, 'C_1')
    if cb is None:
        return None
    db = least(defectbot, 'D_1')
    if db is None:
        return None
    return (g, d, tie, cb, db)

if __name__ == '__main__':
    triples = [(g, d, tie) for g in COOPERATE for d in DEFECT for tie in TIES]
    print(len(COOPERATE), 'statements each,', len(triples), 'triples', file=sys.stderr, flush=True)
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(check, triples, chunksize=20)):
            if r:
                print(r, flush=True)
            if i % 2000 == 0:
                print(i, file=sys.stderr, flush=True)
