"""Matches of the simultaneous-search FairBot of `separate.md`, on the branch
`claude/fairbot-decider-candidates-ijjbyn`:

    "I should cooperate" = □C_2,   "I should defect" = □D_2 ≺ □D_1

against CooperateBot, DefectBot and a copy, with the fewest premises each sentence needs; and
the two changes that lose cooperation with a copy: a tie that does nothing, and one more box
on "I should defect".

    DECIDE_PROVABILITY=/path/to/decide-provability uv run fairbot_matches.py
"""
import os, time
from rtableau import Decider

TIES = {'cooperates': ('≼', '≺'), 'defects': ('≺', '≼'), 'does nothing': ('≺', '≺')}
def definitions(tie='cooperates', boxes=1):
    """C_1, D_1, C_2, D_2: the search is for a proof of either statement, and acts on the first.
    `boxes` is how many are on □D_2 ≺ □D_1 in all: one for the search, as in `separate.md`."""
    c, d = TIES[tie]
    b = '□' * boxes
    return (f'(C_1 ↔ □□C_2 {c} {b}(□D_2 ≺ □D_1))', f'(D_1 ↔ {b}(□D_2 ≺ □D_1) {d} □□C_2)',
            f'(C_2 ↔ □□C_1 {c} {b}(□D_1 ≺ □D_2))', f'(D_2 ↔ {b}(□D_1 ≺ □D_2) {d} □□C_1)')
def all_of(definitions):
    return ' ∧ '.join(f'⊡{d}' for d in definitions)

C1, D1, C2, D2 = definitions()
COPIES = all_of(definitions())
# Where both statements "I should cooperate" are provable, and PA is consistent, both cooperate.
M = '(□□C_2 ∧ □□C_1 ∧ ¬□⊥ → C_1 ∧ C_2)'
FACTS = '⊡(C_1 → □C_1) ∧ ⊡(C_2 → □C_2)'
# No ties: a search that has found either statement has acted on one.
STRICT = definitions('does nothing')
NO_TIE = '(□□C_2 ∨ □(□D_2 ≺ □D_1) → C_1 ∨ D_1)'

SENTENCES = [
    ('CooperateBot', [
        ('cooperates: strip one box',         f'⊡{C1} ∧ ⊡{D1} ∧ ⊡C_2 ∧ ⊡¬D_2 → □C_1'),
        ('not with no box',                   f'⊡{C1} ∧ ⊡{D1} ∧ ⊡C_2 ∧ ⊡¬D_2 → C_1'),
        ('not without ¬D_2',                  f'⊡{C1} ∧ ⊡{D1} ∧ ⊡C_2 → □□□C_1'),
    ]),
    ('DefectBot', [
        ('defects: strip two boxes',          f'⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □□D_1'),
        ('defects: PA+1',                     f'⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □(¬□⊥ → D_1)'),
        ('not with one box',                  f'⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □D_1'),
        ('not without ¬C_2',                  f'⊡{D1} ∧ ⊡D_2 → □□□D_1'),
        ('slower with the unused definition', f'⊡{C1} ∧ ⊡{D1} ∧ ⊡D_2 ∧ ⊡¬C_2 → □□D_1'),
    ]),
    ('A copy', [
        ('1: cooperation is provable if true', f'⊡{C1} → (C_1 → □C_1)'),
        ('2: the same for the copy',           f'⊡{C2} → (C_2 → □C_2)'),
        ('3: the lemma M',                     f'{COPIES} → {M}'),
        ('4: Löb, strip one box',              f'⊡{M} ∧ {FACTS} → □(C_1 ∧ C_2)'),
        ('4: Löb, PA+1',                       f'⊡{M} ∧ {FACTS} → (¬□⊥ → C_1 ∧ C_2)'),
        ('M needs ¬□⊥',                        f'{COPIES} → (□□C_2 ∧ □□C_1 → C_1 ∧ C_2)'),
        ('M needs all four definitions',       f'⊡{C1} ∧ ⊡{D1} ∧ ⊡{C2} → {M}'),
        ('in one piece',                       f'{COPIES} → □(C_1 ∧ C_2)'),
    ]),
    ('A copy, if a tie defects', [
        ('3: the lemma M',                     f'{all_of(definitions("defects"))} → {M}'),
    ]),
    ('A copy, if a tie does nothing', [
        ('M is no theorem',                    f'{all_of(STRICT)} → {M}'),
        ('unless there are no ties',           f'{STRICT[0]} ∧ {STRICT[1]} ∧ {NO_TIE} → {C1}'),
    ]),
    ('A copy, with □□(□D_2 ≺ □D_1)', [
        (f'M is no theorem, if a tie {tie}',   f'{all_of(definitions(tie, 2))} → {M}') for tie in TIES
    ]),
]

def world(letters=(), order=(), sees=()):
    """A world as a Lean term on one line: Lean wants the fields of a term that takes several
    lines to line up."""
    quoted = lambda strings: '[' + ', '.join(f'"{s}"' for s in strings) + ']'
    fields = []
    if letters: fields.append(f'letters := {quoted(letters)}')
    if order:   fields.append(f'order := [{", ".join(quoted(together) for together in order)}]')
    if sees:    fields.append(f'sees := [{", ".join(sees)}]')
    return '{ ' + ', '.join(fields) + ' }' if fields else '{}'
def below(model, n):
    """The model with n worlds above it, in a chain."""
    for _ in range(n):
        model = world(sees=[model])
    return model

# The fork of `separate.md`, for a tie that does nothing: down each branch one finds both
# statements at once, where the other cooperates, and above the fork nobody finds anything.
FORK = below(world(sees=[
    world(['C_2'], order=[['□(□C_2)', '□(□D_2 ≺ □D_1)']], sees=[world(['C_2'], order=[['□D_2'], ['□D_1']])]),
    world(['C_1'], order=[['□(□C_1)', '□(□D_1 ≺ □D_2)']], sees=[world(['C_1'], order=[['□D_1'], ['□D_2']])])]), 3)
# For two boxes, with no ties: a branch where both cooperate, three worlds deep, and one where
# PA+1 is inconsistent and both find "I should defect" first. Neither acts at the world above.
CC, DD = ['C_1', 'C_2'], ['D_1', 'D_2']
NEITHER_ACTS = world(sees=[
    world(CC, order=[['□□C_1'], ['□□(□D_1 ≺ □D_2)']],
          sees=[world(CC, sees=[world(CC, order=[['□D_1'], ['□D_2']])])]),
    world(DD, sees=[world(DD)], order=[['□□(□D_2 ≺ □D_1)', '□□(□D_1 ≺ □D_2)', '□D_1'],
                                       ['□□C_2', '□□C_1', '□D_2']])])

MODELS = [
    ('a tie does nothing: the fork',        f'{all_of(STRICT)} → □□□C_1', FORK),
] + [
    (f'two boxes, a tie {tie}',             f'{all_of(definitions(tie, 2))} → □□□C_1', below(NEITHER_ACTS, 3))
    for tie in TIES
]

if __name__ == '__main__':
    with Decider(os.environ['DECIDE_PROVABILITY'], timeout=10) as d:
        for match, sentences in SENTENCES:
            print(f'\n## {match}\n')
            for name, sentence in sentences:
                start = time.time()
                try:
                    verdict = '⊢' if d.closed(sentence) else '⊬'
                except TimeoutError:
                    verdict = 'out of time'
                print(f'{verdict}  {1000 * (time.time() - start):6.0f} ms  {name}\n      {sentence}')
        print(f'\n## Models where two copies do not cooperate\n\nFORK = {FORK}\n\nNEITHER_ACTS = {NEITHER_ACTS}\n')
        for name, sentence, model in MODELS:
            start = time.time()
            holds = d.satisfied(sentence, model)
            print(f'{"holds" if holds else "fails"}  {1000 * (time.time() - start):6.0f} ms  {name}\n      {sentence}')
