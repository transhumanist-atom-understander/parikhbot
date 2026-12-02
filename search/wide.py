"""A wider search for simultaneous-search bots  X ↔ □C ≺ □D.

Which of C and D the search finds first is a Σ₁ fact, so "PA+k proves it" already makes it true,
and provable in PA. The tests are therefore of the form  premises → □ⁿ(event)  for some n ≤ 3:
  - against CooperateBot the bot finds C,
  - against DefectBot it finds D,
  - against a copy of itself it finds C.
Self-play tableaux are slow, so a pair first has to survive a countermodel written by hand: the
chain where nobody cooperates and boxed formulas that first hold at a world are witnessed together.
A pair that passes is printed as (C, D, n for CooperateBot, n for DefectBot).

    DECIDE_PROVABILITY=... uv run python search/wide.py > search/hits_wide.txt"""
import os, sys
from multiprocessing import Pool
from rtableau import Decider

ATOMS = ['X', 'Y', '¬X', '¬Y']
BOXED = [f'□{a}' for a in ATOMS]
PLAIN = ATOMS + BOXED + [f'¬{b}' for b in BOXED] + [f'□{b}' for b in BOXED]
SIDES = ATOMS + BOXED + ['⊥']
COMPS = [f'□{a} {op} □{b}' for a in SIDES for b in SIDES if a != b for op in '≺≼']
FORMS = PLAIN + COMPS

def sub(f, x, y):
    return f.replace('X', '\0').replace('Y', y).replace('\0', x)
def co(C, D, x='X', y='Y'): return f'(□({sub(C,x,y)}) ≺ □({sub(D,x,y)}))'
def de(C, D, x='X', y='Y'): return f'(□({sub(D,x,y)}) ≺ □({sub(C,x,y)}))'
def bot(C, D, x='X', y='Y'): return f'⊡({x} ↔ {co(C,D,x,y)})'

def chain(n):
    m = '{}'
    for _ in range(n): m = f'{{ sees := [{m}] }}'
    return m
CHAIN = chain(6)

_d = None
def decider():
    global _d
    if _d is None:
        _d = Decider(os.environ['DECIDE_PROVABILITY'], timeout=1)
    return _d

def least(premises, event):
    """The least n ≤ 3 with  premises → □ⁿ(event)  a theorem of R⁻; None if there is none, or on a timeout."""
    for n in (1, 2, 3):
        try:
            if decider().closed(f'({premises}) → {"□" * n}{event}'):
                return n
        except TimeoutError:
            return None
    return None

def check(pair):
    C, D = pair
    d = decider()
    both = f'{bot(C, D)} ∧ {bot(C, D, "Y", "X")}'
    if d.satisfied(f'{both} ∧ ¬X ∧ □¬X', CHAIN):     # nobody cooperates, six worlds deep
        return None
    cb = least(f'{bot(C, D)} ∧ ⊡Y', co(C, D))
    if cb is None:
        return None
    db = least(f'{bot(C, D)} ∧ ⊡¬Y', de(C, D))
    if db is None:
        return None
    return (C, D, cb, db)

if __name__ == '__main__':
    pairs = [(C, D) for C in FORMS for D in FORMS if C != D]
    with Pool(4) as p:
        for r in p.imap_unordered(check, pairs, chunksize=50):
            if r:
                print(r, flush=True)
