"""Simultaneous-search bots, and what the decider says of their matches.

A bot has two statements, "I should cooperate" and "I should defect", and acts on whichever
it finds a proof of first:

    C₁ ↔ □S_C ≺ □S_D        D₁ ↔ □S_D ≺ □S_C

so it can do neither, and never both. A statement is a function of the letters of a match:
`me` and `opp` are the pairs (C, D) of the two players' letters, and `test` the pair of the
opponent's letters in its match against the bot's test bot, for a bot that has one.

What a match comes to is asked of R⁻ as `premises → □ᵏ(¬□ⁿ⊥ → outcome)`: PA proves the
premises, so if that is a theorem then PA+n proves the outcome, which is then true. A claim
with larger k or n follows from one with smaller, so the last of `LEVELS` is the weakest.
"""

import re
from itertools import product

ME, OPP = ('C1', 'D1'), ('C2', 'D2')

#: What CooperateBot and DefectBot do, in place of letters for it.
CB, DB = ('⊤', '⊥'), ('⊥', '⊤')

#: The (k, n) of the claims tried, strongest first.
LEVELS = ((1, 0), (1, 2), (2, 3))


class Bot:
    """A bot by its two statements, each a function `(me, opp, test) -> sentence`."""

    def __init__(self, name, sc, sd):
        self.name, self.sc, self.sd = name, sc, sd

    def defs(self, me, opp, test=None):
        """The two definitions of the bot's actions `me` against `opp`, as premises."""
        sc, sd = f'□({self.sc(me, opp, test)})', f'□({self.sd(me, opp, test)})'
        return [f'⊡({me[0]} ↔ {sc} ≺ {sd})', f'⊡({me[1]} ↔ {sd} ≺ {sc})']


def matches(bot):
    """The premises of the bot's matches: against CooperateBot, DefectBot, a twin (the same
    definitions, of other letters) and itself (the same sentences). For a bot with no test
    bot."""
    me = ('C', 'D')
    return {
        'CB': bot.defs(ME, CB),
        'DB': bot.defs(ME, DB),
        'twin': bot.defs(ME, OPP) + bot.defs(OPP, ME),
        'self': bot.defs(me, me),
    }


def outcomes(match):
    """The outcomes to ask about in a match, by name."""
    if match == 'self':
        return {'C': 'C', 'D': 'D', '-': '¬C ∧ ¬D'}
    if match == 'twin':
        return {'C': 'C1 ∧ C2', 'D': 'D1 ∧ D2', '-': '¬C1 ∧ ¬D1 ∧ ¬C2 ∧ ¬D2'}
    return {'C': 'C1', 'D': 'D1', '-': '¬C1 ∧ ¬D1'}


def letters_of(sentence):
    return set(re.findall(r'[A-Za-z][A-Za-z0-9_{}]*', sentence))


def needed(premises, goal):
    """The premises that bear on the goal: a premise `⊡(L ↔ ...)` defines the letter L, and
    is left out if nothing that is kept has L. What follows from fewer premises follows from
    all of them, and a tableau with fewer is much smaller."""
    defined = {p: m[1] for p in premises if (m := re.match(r'⊡\(([A-Za-z][A-Za-z0-9_{}]*) ↔ ', p))}
    kept, used = [p for p in premises if p not in defined], letters_of(goal)
    for p in kept:
        used |= letters_of(p)
    while True:
        more = [p for p in premises if p not in kept and defined[p] in used]
        if not more:
            return [p for p in premises if p in kept]
        kept += more
        for p in more:
            used |= letters_of(p)


def claim(premises, outcome, k=1, n=0, prune=False):
    """`premises → □ᵏ(¬□ⁿ⊥ → outcome)`, or `□ᵏ outcome` for n = 0: with `prune`, of the
    premises that are `needed` only."""
    goal = f'¬{"□" * n}⊥ → ({outcome})' if n else outcome
    goal = f'{"□" * k}({goal})' if k else goal
    if prune:
        premises = needed(premises, goal)
    return f'({" ∧ ".join(premises)}) → {goal}'


def chain(height, letters, orders=None):
    """A chain of `height` + 1 worlds as a Lean term: `letters` are true at each, or
    `letters[i]` at the world at depth i if it is a list of lists, and `orders[i]` is the
    order of the world at depth i, the root's being `orders[0]`."""
    orders = orders or {}
    term = None
    for depth in range(height, -1, -1):
        here = letters[depth] if letters and isinstance(letters[0], list) else letters
        fields = []
        if here:
            fields.append('letters := [' + ', '.join(f'"{a}"' for a in here) + ']')
        if orders.get(depth):
            ranks = ', '.join('[' + ', '.join(f'"{b}"' for b in rank) + ']' for rank in orders[depth])
            fields.append(f'order := [{ranks}]')
        if term:
            fields.append(f'sees := [{term}]')
        term = '{ ' + ', '.join(fields) + ' }' if fields else '{}'
    return term


def chains(bot, match, height=6, low=1):
    """Chains to try as countermodels in a match of the bot, the likeliest first: the bot
    does the same at every world but the lowest `low`, where it does anything, and the root,
    and each of those lowest worlds, witnesses "I should cooperate" first, or "I should
    defect", or neither before the other. In a match against a twin the two do the same."""
    sides = {'CB': (ME, CB), 'DB': (ME, DB), 'self': (('C', 'D'), ('C', 'D')), 'twin': (ME, OPP)}
    me, opp = sides[match]
    acts = [[me[1]], [me[0]], []]
    firsts = [[], [f'□({bot.sd(me, opp, None)})'], [f'□({bot.sc(me, opp, None)})']]
    if match == 'twin':
        acts = [[me[1], opp[1]], [me[0], opp[0]], []]
        firsts = [[], firsts[1] + [f'□({bot.sd(opp, me, None)})'], firsts[2] + [f'□({bot.sc(opp, me, None)})']]
    firsts = [[first] if first else [] for first in firsts]
    for n in range(low + 1):
        for top in acts:
            for bottom in product(acts, repeat=n):
                letters = [top] * (height + 1 - n) + list(bottom)
                for root in firsts:
                    for lows in product(firsts, repeat=n):
                        orders = {0: root, **{height + 1 - n + i: o for i, o in enumerate(lows)}}
                        yield chain(height, letters, orders)


def refuted(d, bot, match, outcome, level=LEVELS[-1], height=6, low=1):
    """A chain of `chains` in which the outcome's claim at `level` fails, so that it is not a
    theorem at that level or a stronger one: `None` if there is none, or none that is checked
    in time. The level needs a chain of height k + n or more."""
    sentence = claim(matches(bot)[match], outcome, *level)
    for model in chains(bot, match, height, low):
        try:
            if not d.satisfied(sentence, model):
                return model
        except TimeoutError:
            pass
    return None


def verdict(d, bot, match, wanted, levels=LEVELS):
    """Whether the outcome named `wanted` is what the match comes to, and why: `(True, level)`
    if it is a theorem, at the strongest level it is seen to be one; `(False, model)` if a chain is a countermodel at the
    weakest level; `(False, 'open')` if the tableau at the weakest level is open;
    `(False, 'not')` if the outcome's negation is a theorem at a level, which the premises,
    being true, then rule the outcome out by; and `(None, None)` if none is found in time."""
    outcome = outcomes(match)[wanted]
    model = refuted(d, bot, match, outcome, levels[-1], low=0)
    if model:
        return False, model
    premises = matches(bot)[match]
    for level in reversed(levels):
        try:
            if d.closed(claim(premises, outcome, *level, prune=True)):
                return True, strongest(d, premises, outcome, levels, level)
            if level == levels[-1]:
                return False, 'open'
        except TimeoutError:
            pass
    for level in reversed(levels):
        try:
            if d.closed(claim(premises, f'¬({outcome})', *level, prune=True)):
                return False, 'not'
        except TimeoutError:
            pass
    return None, None


def strongest(d, premises, outcome, levels, level):
    """The first of `levels` at which the outcome is seen to be a theorem, given that it is
    one at `level`."""
    for strong in levels:
        if strong == level:
            break
        try:
            if d.closed(claim(premises, outcome, *strong, prune=True)):
                return strong
        except TimeoutError:
            pass
    return level


def everyone(bot, match, act, height=6):
    """The chain where everyone does `act`, 'C' or 'D', at every world, and the root
    witnesses the statements for that act before all else: a model of the bot's match against
    itself, or its twin, if the decider says the premises are satisfied by it."""
    sides = {'self': (('C', 'D'), ('C', 'D')), 'twin': (ME, OPP)}
    me, opp = sides[match]
    statement = bot.sc if act == 'C' else bot.sd
    i = 0 if act == 'C' else 1
    first = [f'□({statement(me, opp, None)})']
    here = [me[i]]
    if match == 'twin':
        first.append(f'□({statement(opp, me, None)})')
        here.append(opp[i])
    return chain(height, here, {0: [first]})
