"""A search for a model where two copies don't cooperate, for a triple that `separate_copy.py`
leaves open. It evaluates formulas itself, to try many models fast, so nothing it finds is to
be believed until the decider has said the same of it: `find` gives a model as a Lean term,
and `separate_copy.py`-style, `confirmed` asks the decider.

A model is a tree under five worlds one below the other: two branches, each a few worlds one
below the other, the second branch the first with the players traded. Orders are drawn at
random, at each world, for the boxed formulas the statements compare and the boxed statements
themselves; the sentence letters start at random and are set, again and again, to what the
definitions say, until they stay as they are.

    DECIDE_PROVABILITY=... uv run python search/find_model.py search/lemmas_separate.txt > search/models_separate.txt"""
import ast, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from separate import TIES, bot, swap

# Formulas, as nested tuples.

def parse(s):
    tokens = re.findall(r'[¬□()≺≼∧∨→↔⊥]|[^\s¬□()≺≼∧∨→↔⊥]+', s)
    def prefix():
        t = tokens.pop(0)
        if t == '¬': return ('neg', prefix())
        if t == '□': return ('box', prefix())
        if t == '⊥': return ('bot',)
        if t == '(':
            a = binary(0)
            assert tokens.pop(0) == ')'
            return a
        return ('atom', t)
    def comparison():
        a = prefix()
        if tokens and tokens[0] in '≺≼':
            op = tokens.pop(0)
            b = prefix()
            assert a[0] == b[0] == 'box'
            return ('prec' if op == '≺' else 'preceq', a[1], b[1])
        return a
    OPS = ['↔', '→', '∨', '∧']
    def binary(level):
        if level == len(OPS):
            return comparison()
        a = binary(level + 1)
        if tokens and tokens[0] == OPS[level]:
            tokens.pop(0)
            return ({'↔': 'iff', '→': 'imp', '∨': 'or', '∧': 'and'}[OPS[level]], a, binary(level))
        return a
    a = binary(0)
    assert not tokens, tokens
    return a

def spell(a):
    match a:
        case ('atom', p): return p
        case ('bot',): return '⊥'
        case ('neg', b): return f'¬{spell(b)}'
        case ('box', b): return f'□{spell(b)}'
        case ('prec', b, c): return f'(□{spell(b)} ≺ □{spell(c)})'
        case ('preceq', b, c): return f'(□{spell(b)} ≼ □{spell(c)})'
        case (op, b, c): return f'({spell(b)} {dict(iff="↔", imp="→", **{"or": "∨", "and": "∧"})[op]} {spell(c)})'

def boxed(a):
    """The formulas B for the boxed formulas □B in `a`, those of its comparisons too."""
    match a:
        case ('box', b): return {b} | boxed(b)
        case ('prec' | 'preceq', b, c): return {b, c} | boxed(b) | boxed(c)
        case _: return set().union(*(boxed(b) for b in a[1:] if isinstance(b, tuple)))

# A tree: world 0 at the top, `parent[w]` above `w`.

class Tree:
    def __init__(self, parent):
        self.parent = parent
        self.n = len(parent)
        self.path = [[] for _ in parent]                 # from the top down to the world
        for w in range(self.n):
            self.path[w] = (self.path[parent[w]] if parent[w] is not None else []) + [w]
        self.below = [[v for v in range(self.n) if w in self.path[v][:-1]] for w in range(self.n)]

class Model:
    def __init__(self, tree, letters, tier):
        self.tree, self.letters, self.tier = tree, letters, tier   # letters[w]: set; tier[w]: formula -> int
        self.memo = {}

    def holds(self, a, w):
        key = (a, w)
        if key not in self.memo:
            self.memo[key] = self.compute(a, w)
        return self.memo[key]

    def when(self, b, w):
        """When □b, which holds at w, was witnessed: the first world down to w where it holds, and its tier there."""
        for depth, v in enumerate(self.tree.path[w]):
            if self.holds(('box', b), v):
                return (depth, self.tier[v].get(b, 99))

    def compute(self, a, w):
        match a:
            case ('atom', p): return p in self.letters[w]
            case ('bot',): return False
            case ('neg', b): return not self.holds(b, w)
            case ('and', b, c): return self.holds(b, w) and self.holds(c, w)
            case ('or', b, c): return self.holds(b, w) or self.holds(c, w)
            case ('imp', b, c): return not self.holds(b, w) or self.holds(c, w)
            case ('iff', b, c): return self.holds(b, w) == self.holds(c, w)
            case ('box', b): return all(self.holds(b, v) for v in self.tree.below[w])
            case ('prec', b, c):
                return self.holds(('box', b), w) and (not self.holds(('box', c), w) or self.when(b, w) < self.when(c, w))
            case ('preceq', b, c):
                return self.holds(('box', b), w) and (not self.holds(('box', c), w) or self.when(b, w) <= self.when(c, w))

    def lean(self, w=0):
        fields = []
        if self.letters[w]:
            fields.append(f'letters := {json.dumps(sorted(self.letters[w]))}')
        tiers = sorted(set(self.tier[w].values()))
        if tiers:
            order = [[f'□{spell(b)}' for b in sorted(self.tier[w], key=repr) if self.tier[w][b] == t] for t in tiers]
            fields.append(f'order := {json.dumps(order, ensure_ascii=False)}')
        sees = [v for v in range(self.tree.n) if self.tree.parent[v] == w]
        if sees:
            fields.append(f'sees := [{", ".join(self.lean(v) for v in sees)}]')
        return '{ ' + ', '.join(fields) + ' }'

TOP = 5
BOXES = '□' * TOP

def fork(length):
    """`TOP` worlds one below the other, then two branches of `length` worlds; the worlds of the first and of the second."""
    parent = [None] + list(range(TOP - 1))
    branches = []
    for _ in range(2):
        branch, above = [], TOP - 1
        for _ in range(length):
            parent.append(above)
            above = len(parent) - 1
            branch.append(above)
        branches.append(branch)
    return Tree(parent), branches

def swapped(a):
    return parse(swap(spell(a)))

def find(g, d, tie, tries=4000, seed=0):
    """A model, as a Lean term, where the definitions of two copies hold at every world and
    player 1 doesn't cooperate at some world of a branch, or None: `tries` random draws for
    each shape."""
    rng = random.Random(seed)
    c, dd = TIES[tie]
    rhs = {}
    for i, (gi, di) in enumerate([(g, d), (swap(g), swap(d))], 1):
        rhs[f'C_{i}'] = parse(f'□({gi}) {c} □({di})')
        rhs[f'D_{i}'] = parse(f'□({di}) {dd} □({gi})')
    pool = sorted(set().union(*(boxed(a) for a in rhs.values())), key=repr)
    mirror = {b: swapped(b) for b in pool}
    states = [set(), {'C_1'}, {'D_1'}, {'C_2'}, {'D_2'}, {'C_1', 'C_2'}, {'C_1', 'D_2'}, {'D_1', 'C_2'}, {'D_1', 'D_2'}]
    for length in (2, 1, 3):
        tree, (first, second) = fork(length)
        for _ in range(tries):
            letters = [set() for _ in range(tree.n)]
            tier = [dict() for _ in range(tree.n)]
            held = set()
            for w, v in zip(first, second):
                held = held | rng.choice(states) if rng.random() < 0.5 else held
                if any({f'C_{i}', f'D_{i}'} <= held for i in (1, 2)):
                    held = set(letters[tree.parent[w]])
                letters[w] = set(held)
                letters[v] = {swap(p) for p in held}
                for b in pool:
                    if rng.random() < 0.7:
                        tier[w][b] = rng.randrange(3)
                        tier[v][mirror[b]] = tier[w][b]
            for _ in range(8):
                m = Model(tree, letters, tier)
                new = [{p for p in rhs if m.holds(rhs[p], w)} for w in range(tree.n)]
                if new == letters:
                    break
                letters = new
            else:
                continue
            if not all('C_1' in letters[w] for w in first + second):
                return Model(tree, letters, tier).lean()
    return None

def confirmed(decider, g, d, tie, model):
    """Whether the decider has it that `model` is one where the definitions of two copies hold
    and □ⁿC_1 doesn't, for n = `TOP`, and so for every n up to that."""
    return decider.satisfied(f'{bot(g, d, tie)} ∧ {bot(g, d, tie, 2)} ∧ ¬{BOXES}C_1', model)

if __name__ == '__main__':
    from rtableau import Decider
    with Decider(os.environ['DECIDE_PROVABILITY'], timeout=10) as decider:
        for l in open(sys.argv[1]):
            g, d, tie, cb, db, way = ast.literal_eval(l)
            if way is None:
                model = find(g, d, tie)
                if model is not None and not confirmed(decider, g, d, tie, model):
                    model = 'NOT CONFIRMED: ' + model
                print((g, d, tie, cb, db, model), flush=True)
