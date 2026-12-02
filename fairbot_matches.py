"""Matches of the bot with
    "I should cooperate" = □C_2,   "I should defect" = □(□D_2 ≺ □D_1)
against CooperateBot, DefectBot and another bot of its type.

    DECIDE_PROVABILITY=/path/to/decide-provability uv run fairbot_matches.py
"""
import os, time
from rtableau import Decider

# C_1: the bot cooperates, D_1: it defects; C_2, D_2: its opponent does.
# It searches for a proof of either statement and acts on the first it finds.
C1 = '(C_1 ↔ □□C_2 ≺ □□(□D_2 ≺ □D_1))'
D1 = '(D_1 ↔ □□(□D_2 ≺ □D_1) ≺ □□C_2)'
# The same bot in the other seat.
C2 = '(C_2 ↔ □□C_1 ≺ □□(□D_1 ≺ □D_2))'
D2 = '(D_2 ↔ □□(□D_1 ≺ □D_2) ≺ □□C_1)'
# No ties: a search that has found either statement has acted on one, and of two proofs one is first.
T1 = '(□□C_2 ∨ □□(□D_2 ≺ □D_1) → C_1 ∨ D_1)'
T2 = '(□□C_1 ∨ □□(□D_1 ≺ □D_2) → C_2 ∨ D_2)'
T3 = '(□D_1 ∨ □D_2 → □D_1 ≺ □D_2 ∨ □D_2 ≺ □D_1)'
EVERYTHING = f'⊡{C1} ∧ ⊡{D1} ∧ ⊡{C2} ∧ ⊡{D2} ∧ ⊡{T1} ∧ ⊡{T2} ∧ ⊡{T3}'

SENTENCES = [
    ('CooperateBot', [
        ('cooperates: strip three boxes',     f'⊡{C1} ∧ ⊡C_2 ∧ ⊡¬D_2 → □□□C_1'),
        ('cooperates: PA+2',                  f'⊡{C1} ∧ ⊡C_2 ∧ ⊡¬D_2 → □(¬□□⊥ → C_1)'),
        ('not with two boxes',                f'⊡{C1} ∧ ⊡C_2 ∧ ⊡¬D_2 → □□C_1'),
        ('not in PA+1',                       f'⊡{C1} ∧ ⊡C_2 ∧ ⊡¬D_2 → □(¬□⊥ → C_1)'),
        ('not without ¬D_2',                  f'⊡{C1} ∧ ⊡{D1} ∧ ⊡C_2 → □□□C_1'),
    ]),
    ('DefectBot', [
        ('defects: strip two boxes',          f'⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □□D_1'),
        ('defects: PA+1',                     f'⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □(¬□⊥ → D_1)'),
        ('not with one box',                  f'⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □D_1'),
        ('not without ¬C_2',                  f'⊡{C1} ∧ ⊡{D1} ∧ ⊡D_2 → □□D_1'),
        ('slower with the unused definition', f'⊡{C1} ∧ ⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □□D_1'),
    ]),
    ('Never both', [
        ('C_1 and D_1 exclude each other',    f'{C1} ∧ {D1} → ¬(C_1 ∧ D_1)'),
    ]),
    ('Itself', [
        ('1 doesn\'t defect: PA+3',           f'⊡{D1} ∧ ⊡{D2} → (D_1 → □□□⊥)'),
        ('2 doesn\'t defect: PA+3',           f'⊡{D1} ∧ ⊡{D2} → (D_2 → □□□⊥)'),
        ('not in PA+2',                       f'⊡{D1} ∧ ⊡{D2} → (D_1 → □□⊥)'),
        ('they do the same: PA+2',            f'⊡{C1} ∧ ⊡{C2} → (¬□□⊥ → (C_1 ↔ C_2))'),
        ('not in PA+1',                       f'⊡{C1} ∧ ⊡{C2} → (¬□⊥ → (C_1 ↔ C_2))'),
        ('Löb\'s premise, but for □⊥',        f'⊡{C1} ∧ ⊡{C2} → (¬□⊥ ∧ □(C_1 ∧ C_2) → C_1 ∧ C_2)'),
        ('not without ¬□⊥',                   f'⊡{C1} ∧ ⊡{C2} → (□(C_1 ∧ C_2) → C_1 ∧ C_2)'),
    ]),
]

# Models for the match against itself, as Lean terms. None has a tie where T1, T2, T3 ask for none.
def world(letters=(), order=(), sees=()):
    """A world as a Lean term on one line: Lean wants the fields of a term that takes several
    lines to line up."""
    quoted = lambda strings: '[' + ', '.join(f'"{s}"' for s in strings) + ']'
    fields = []
    if letters: fields.append(f'letters := {quoted(letters)}')
    if order:   fields.append(f'order := [{", ".join(quoted(together) for together in order)}]')
    if sees:    fields.append(f'sees := [{", ".join(sees)}]')
    return '{ ' + ', '.join(fields) + ' }' if fields else '{}'

CC = ['C_1', 'C_2']
DD = ['D_1', 'D_2']
# PA+1 is inconsistent here, and both find "I should defect" first.
DEFECT_BRANCH = world(DD, sees=[world(DD)],
                      order=[['□□(□D_2 ≺ □D_1)', '□□(□D_1 ≺ □D_2)', '□D_1'],
                             ['□□C_2', '□□C_1', '□D_2']])
# Both cooperate here, three worlds deep.
COOPERATE_BRANCH = world(CC, order=[['□□C_1'], ['□□(□D_1 ≺ □D_2)']],
                         sees=[world(CC, sees=[world(CC, order=[['□D_1'], ['□D_2']])])])
# Both cooperate everywhere: a chain of four worlds.
BOTH_COOPERATE = world(CC, sees=[COOPERATE_BRANCH])
# Neither does anything at the first world, which sees both branches.
NEITHER_ACTS = world(sees=[COOPERATE_BRANCH, DEFECT_BRANCH])
def below(model, n):
    """The model with n worlds above it, in a chain."""
    for _ in range(n):
        model = world(sees=[model])
    return model

MODELS = [
    ('both cooperate, consistently',        f'{EVERYTHING} ∧ ¬□□□⊥ ∧ C_1 ∧ C_2', BOTH_COOPERATE),
    ('neither acts, consistently',          f'{EVERYTHING} ∧ ¬□□□⊥ ∧ ¬C_1 ∧ ¬C_2 ∧ ¬D_1 ∧ ¬D_2', NEITHER_ACTS),
    ('so cooperation is no theorem: PA+3',  f'{EVERYTHING} → (¬□□□⊥ → C_1)', NEITHER_ACTS),
] + [
    (f'nor with {n} boxes to strip',        f'{EVERYTHING} → {"□" * n}(¬□□□⊥ → C_1)', below(NEITHER_ACTS, n))
    for n in (1, 3, 10)
]

if __name__ == '__main__':
    with Decider(os.environ['DECIDE_PROVABILITY']) as d:
        for match, sentences in SENTENCES:
            print(f'\n## {match}\n')
            for name, sentence in sentences:
                start = time.time()
                try:
                    verdict = '⊢' if d.closed(sentence) else '⊬'
                except TimeoutError:
                    verdict = 'out of time'
                print(f'{verdict}  {1000 * (time.time() - start):6.0f} ms  {name}\n      {sentence}')
        print(f'\n## Itself: models\n\nBOTH_COOPERATE = {BOTH_COOPERATE}\n\nNEITHER_ACTS = {NEITHER_ACTS}\n')
        for name, sentence, model in MODELS:
            start = time.time()
            holds = d.satisfied(sentence, model)
            print(f'{"holds" if holds else "fails"}  {1000 * (time.time() - start):6.0f} ms  {name}\n      {sentence}')
