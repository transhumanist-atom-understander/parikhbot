"""Every bot whose two statements are small sentences of the letters of its match, tried as a
FairBot: does it find "I should cooperate" against CooperateBot, find "I should defect"
against DefectBot, and cooperate with itself?

    DECIDE_PROVABILITY=/path/to/decide-provability uv run search.py > search.txt

A bot passes a match by a theorem of the decider's. It fails one by a chain that the decider
checks to be a countermodel, or by a tableau that doesn't close.
"""

import os
import sys
from itertools import combinations, permutations
from multiprocessing import Pool

from rtableau import Decider

from bots import Bot, everyone, matches, verdict

LETTERS = ['{Cm}', '{Dm}', '{Co}', '{Do}']
WANTED = {'CB': 'C', 'DB': 'D', 'self': 'C'}


def statements():
    """The statements tried: the letters and their negations, those boxed once, the letters
    boxed twice or unprovable, ⊥ and □⊥, a comparison of two letters, and a conjunction of two
    of the letters, negated or boxed."""
    literals = LETTERS + [f'¬{a}' for a in LETTERS]
    simple = literals + [f'□{a}' for a in literals] + [f'¬□{a}' for a in LETTERS] \
        + [f'□□{a}' for a in LETTERS] + ['⊥', '□⊥']
    compared = [f'□{a} ≺ □{b}' for a, b in permutations(LETTERS, 2)]
    parts = literals + [f'□{a}' for a in LETTERS]
    both = [f'{a} ∧ {b}' for a, b in combinations(parts, 2) if a.lstrip('¬□') != b.lstrip('¬□')]
    return simple + compared + both


def bot(sc, sd):
    fill = lambda s: lambda me, opp, test=None: s.format(Cm=me[0], Dm=me[1], Co=opp[0], Do=opp[1])
    return Bot(f'{sc}  |  {sd}', fill(sc), fill(sd))


def start():
    global d
    d = Decider(os.environ['DECIDE_PROVABILITY'], timeout=1)


def tried(pair):
    """The verdicts on the bot with the statements `pair`, in each match, and for a bot that
    passes against DefectBot, whether everyone defecting is a model of its match against
    itself, and against a twin."""
    b = bot(*pair)
    found = {'bot': pair}
    for match, wanted in WANTED.items():
        found[match] = verdict(d, b, match, wanted, ((1, 0), (2, 3)))
    if found['DB'][0]:
        found['all defect'] = tuple(
            d.satisfied(' ∧ '.join(matches(b)[m]), everyone(b, m, 'D')) for m in ('self', 'twin'))
        found['all cooperate'] = d.satisfied(' ∧ '.join(matches(b)['self']), everyone(b, 'self', 'C'))
    return found


def why(ok, reason):
    if ok is None:
        return 'unknown'
    if ok:
        return f'a theorem at {reason}'
    return 'fails by a countermodel' if reason.startswith('{') else 'fails by an open tableau'


if __name__ == '__main__':
    ss = statements()
    pairs = [(sc, sd) for sc in ss for sd in ss if sc != sd]
    results = []
    with Pool(3, start) as pool:
        for r in pool.imap(tried, pairs, chunksize=10):
            results.append(r)
            if len(results) % 200 == 0:
                print(len(results), file=sys.stderr, flush=True)
    print(f'{len(ss)} statements, {len(pairs)} bots')
    for match in WANTED:
        ok = [r[match] for r in results]
        models = sum(o is False and reason.startswith('{') for o, reason in ok)
        print(f'{match}: {sum(o is True for o, _ in ok)} pass, {sum(o is False for o, _ in ok)} fail '
              f'({models} by a countermodel), {sum(o is None for o, _ in ok)} unknown')
    passing = [r for r in results if all(r[m][0] for m in WANTED)]
    possible = [r for r in results if all(r[m][0] is not False for m in WANTED)]
    print(f'pass all three: {len(passing)}; not seen to fail any: {len(possible)}')
    fair = [r for r in results if r['CB'][0] and r['DB'][0]]
    print(f'pass against CooperateBot and DefectBot: {len(fair)}')
    print(f'  of those, everyone defecting is a model of the match against itself: {sum(r["all defect"][0] for r in fair)}')
    print(f'  and of the match against a twin: {sum(r["all defect"][1] for r in fair)}')
    print(f'  and everyone cooperating a model of the match against itself: {sum(r["all cooperate"] for r in fair)}')
    found = [r for r in results if r['DB'][0]]
    print(f'pass against DefectBot: {len(found)}; everyone defecting is a model of the match against '
          f'itself: {sum(r["all defect"][0] for r in found)}, against a twin: {sum(r["all defect"][1] for r in found)}')
    print()
    print('Not seen to fail any match (S_C | S_D):')
    for r in possible:
        print(f'  {r["bot"][0]}  |  {r["bot"][1]}   ' + ', '.join(f'{m}: {why(*r[m])}' for m in WANTED))
    print()
    print('Pass against CooperateBot and DefectBot (S_C | S_D):')
    for r in fair:
        print(f'  {r["bot"][0]}  |  {r["bot"][1]}')
    print()
    print('Pass against DefectBot, and everyone defecting is not a model against itself or a twin:')
    for r in found:
        if not all(r['all defect']):
            print(f'  {r["bot"][0]}  |  {r["bot"][1]}   {r["all defect"]}')
    print()
    print('Unknown in some match, and failing none:')
    for r in possible:
        if any(r[m][0] is None for m in WANTED):
            print(f'  {r["bot"][0]}  |  {r["bot"][1]}   ' + ', '.join(f'{m}: {why(*r[m])}' for m in WANTED))
