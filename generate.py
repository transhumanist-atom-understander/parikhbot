import os
from rtableau import Decider

def decision(decider, sentence):
    symbol = r'\vdash' \
            if decider.closed(sentence) \
            else r'\nvdash'
    return rf'$$\mathrm{{R}}^- {symbol} {decider.sentence_tex(sentence)}$$'

with Decider(os.environ['DECIDE_PROVABILITY']) as d:
    print(f'''
Against CooperateBot:

{decision(d, '(⊡(X ↔ □□Y ≺ □X) ∧ ⊡Y) → □X')}
''')
