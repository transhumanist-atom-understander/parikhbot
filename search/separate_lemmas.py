"""Two copies cooperating, by lemmas: the tableau for it is too large in one piece.

`route(decider, g, d, tie)` tries five ways to show that two copies of the triple cooperate,
and gives the first that works, or None. Each is a list of sentences, all theorems if it
works: lemmas about "I should defect" alone, with sentence letters p and q for the two
"I should cooperate" statements; what "I should cooperate" itself gives; and Löb's theorem,
on the lemmas as premises, with p and q again. A lemma's premises are the definitions, which
hold boxed too, so it holds at every world, which is how the last step takes it: ⊡lemma.

`facts` are what the definitions give of the four sentences whatever the statements are: each
holds boxed if it holds, and nobody both cooperates and defects.

  M, L, P  conclude  □(C_1 ∧ C_2)
  Q, N     conclude  □□(C_1 ∧ C_2)

    DECIDE_PROVABILITY=... uv run python search/separate_lemmas.py search/copy_separate.txt > search/lemmas_separate.txt"""
import ast, os, sys
from rtableau import Decider
sys.path.insert(0, os.path.dirname(__file__))
from separate import TIES, swap

def facts(i):
    return f'((C_{i} → □C_{i}) ∧ (D_{i} → □D_{i}) ∧ ¬(C_{i} ∧ D_{i}))'
FACTS = f'({facts(1)} ∧ {facts(2)})'

def definition(i, d, tie):
    """The definitions of player `i`, with "I should defect" `d` for player 1, and p or q for "I should cooperate"."""
    c, dd = TIES[tie]
    g, dl = ('p', d) if i == 1 else ('q', swap(d))
    return f'⊡(C_{i} ↔ □{g} {c} □({dl})) ∧ ⊡(D_{i} ↔ □({dl}) {dd} □{g})'

def definitions(d, tie):
    return f'{definition(1, d, tie)} ∧ {definition(2, d, tie)}'

A = '(¬□⊥ → C_1 ∧ C_2)'
Q = '(¬□□⊥ → C_1 ∧ C_2)'
BOTH = '(C_1 ∧ C_2)'
LOEB = '(□□C_1 ∧ □□C_2 → □C_1 ∧ □C_2)'
M = '(□p ∧ □q ∧ ¬□⊥ → C_1 ∧ C_2)'
L1 = '(□p ∧ □q → □C_1 ∧ □C_2)'
L2 = '((□p ∧ □C_2 → □C_1) ∧ (□q ∧ □C_1 → □C_2))'
N1 = '(□p ∧ □q ∧ ¬□⊥ → □¬D_1 ∧ □¬D_2)'
N2 = '(□p ∧ □q ∧ ¬□□⊥ → C_1 ∧ C_2)'

def sentences(g, d, tie, way):
    """The theorems that make the proof, by `way`, that two copies of the triple cooperate."""
    g1, g2 = f'□({g})', f'□({swap(g)})'
    defs = definitions(d, tie)
    known = [f'({definition(1, d, tie)}) → {facts(1)}', f'({definition(2, d, tie)}) → {facts(2)}']
    if way == 'M':
        return known + [f'({defs}) → {M}',
                        f'(⊡{FACTS} ∧ □{A}) → {g1} ∧ {g2}',
                        f'(⊡{M} ∧ ⊡(□{A} → □p ∧ □q)) → {A} ∧ □{A}',
                        f'(⊡{FACTS} ∧ {A} ∧ □{A}) → □{BOTH}']
    if way == 'L':
        return known + [f'({defs}) → {L1}',
                        f'(⊡{FACTS} ∧ □□C_1 ∧ □□C_2) → {g1} ∧ {g2}',
                        f'(⊡{L1} ∧ ⊡(□□C_1 ∧ □□C_2 → □p ∧ □q)) → □{BOTH}']
    if way == 'P':
        return [f'({defs}) → {L1}',
                f'({defs}) → {L2}',
                f'(□□C_2 ∧ ¬□C_1 → {g1}) ∧ (□□C_1 ∧ ¬□C_2 → {g2})',
                f'⊡({L1} ∧ {L2} ∧ (□□C_2 ∧ ¬□C_1 → □p) ∧ (□□C_1 ∧ ¬□C_2 → □q)) → ⊡{LOEB}',
                f'⊡{LOEB} → □{BOTH}']
    if way == 'Q':
        return known + [f'({defs}) → {N2}',
                        f'(⊡{FACTS} ∧ □{Q}) → {g1} ∧ {g2}',
                        f'(⊡{N2} ∧ ⊡(□{Q} → □p ∧ □q)) → {Q} ∧ □{Q}',
                        f'(⊡{FACTS} ∧ {Q} ∧ □{Q}) → □□{BOTH}']
    if way == 'N':
        return known + [f'({defs}) → {N1}',
                        f'({defs}) → {N2}',
                        f'⊡({g1} ∧ {g2} ∧ ¬□⊥ → □¬D_1 ∧ □¬D_2) → {g1} ∧ {g2}',
                        f'(⊡{N2} ∧ ⊡(□p ∧ □q) ∧ ⊡{FACTS}) → □□{BOTH}']

def closed(decider, sentence):
    try:
        return decider.closed(sentence)
    except TimeoutError:
        return False

def route(decider, g, d, tie):
    for way in 'MLPQN':
        if all(closed(decider, s) for s in sentences(g, d, tie, way)):
            return way
    return None

if __name__ == '__main__':
    with Decider(os.environ['DECIDE_PROVABILITY'], timeout=60) as decider:
        for l in open(sys.argv[1]):
            g, d, tie, cb, db, model = ast.literal_eval(l)
            if model is None:
                print((g, d, tie, cb, db, route(decider, g, d, tie)), flush=True)
