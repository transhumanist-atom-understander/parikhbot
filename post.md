I like the idea of "open source game theory", where programs play one-shot games with access to each other's source code.
MIRI ran [a prisoner's dilemma tournament](https://arxiv.org/abs/1401.5577) between bots that decide whether to cooperate or defect based on what they can prove about the other player's actions.

Personally I would say the results were a disappointment, both because of the weird form of their best-performing player PrudentBot, and the weird behavior of [Modal UDT](https://www.lesswrong.com/posts/5bd75cc58225bf0670374ed6/an-implementation-of-modal-udt), the decision theory of the same general form as the bots.
But I'm not ready to give up on proof-based agents.

Maybe the problem is not proof-based bots, but the "modal agents" used in the MIRI paper, which are of a specific form.
We could say each bot corresponds to a different formalization of "I should cooperate".
The algorithm is: cooperate if there's a proof of "I should cooperate" in $\mathrm{PA}$, defect otherwise.
I don't like this "otherwise" branch.
If you want to implement the modal agent as a proof search, you need to add some maximum proof size where you give up and go to the "otherwise" branch.

My thought was instead a simultaneous proof search.
Search through all proofs, and stop when you hit a proof of either "I should cooperate" or "I should defect".
Act on whichever comes first.

I had high hopes that this variant would fix everything else I didn't like about modal agents.
But when I explained the idea to [Vivek Hebbar](https://www.lesswrong.com/users/vivek-1), he was pessimistic.
His intuition was that I would just end up reproducing the same bots.

Now I have my first bit of progress to report, but it supports the pessimistic perspective.
It's just a simultaneous-search version of FairBot from the original tournament.
It's also weird-looking and not what I expected, so I hope we can make some sense of it.

As in the original MIRI tournament, I do not actually run proof searches, but use provability logic.
As it turns out there is [an extension of provability logic that talks about orderings of proofs](https://github.com/transhumanist-atom-understander/decide-provability), which is what I need to answer what's proved first in a simultaneous search.
All the results were found by playing around with [a vibecoded decider for this logic](https://github.com/transhumanist-atom-understander/decide-provability).
You can see the sentences decided in [the git repo for this post](https://github.com/transhumanist-atom-understander/parikhbot).

## Defining the simultaneous search FairBot

The original FairBot's definition was: cooperate if there's a $\mathrm{PA}$ proof my opponent cooperates, defect otherwise.
It cooperates with CooperateBot (an unconditional cooperator).
It defects against DefectBot, but needs $\mathrm{PA}+1$ to prove the nonexistence of the proof it's looking for.
It cooperates against another FairBot.

The simultaneous search FairBot, I'll call a Parikhian FairBot.
I'll explain "Parikhian" later, but I call it a FairBot because it cooperates with CooperateBot, defects on DefectBot, and cooperates with another instance of itself.

The Parikhian FairBot cooperates if and only if it finds a proof that there's a proof of its opponent's cooperation, before it finds a proof of its own cooperation.

Hard to read?
Let's slow down.
I'm the FairBot.
I search through proofs of either "I should cooperate" or "I should defect".
"I should cooperate" is not "my opponent cooperates", as in the original FairBot, but "there exists a proof my opponent cooperates".
And I defect when I see a proof of my own cooperation!

This "proof there's a proof" gets easier when we use the modal logic notation.
$X$ is the Parikhian FairBot cooperates, $Y$ is its opponent cooperates.
$X$ iff there's a proof of $\Box Y$ before a proof of $X$.

In the literature on ordering proofs, there's a notation $\Box A \prec \Box B$, meaning there's a lower-numbered proof of $A$ than $B$.
In that notation:

$$X \leftrightarrow \Box\Box Y \prec \Box X$$

## What's weird about the new FairBot

If I prove I cooperate, I immediately defect?
Weird, but familiar... is that just [the chicken rule](https://www.lesswrong.com/posts/Bj244uWzDBXvE2N2S/a-model-of-udt-with-a-halting-oracle)?
I never understood that.

Also weird: why two boxes?
I tried it with only one box, and I didn't get self-cooperation.
I have no more insight into it than that.

## Where this came from

When the original FairBot plays against an exact copy of itself, we end up with the sentence "FairBot cooperates with itself, iff there's a proof that FairBot cooperates with itself".
Such a sentence asserting its own provability is sometimes called a Henkin sentence:

$$H \leftrightarrow \Box H$$

Whereas the Gödel sentence asserts its own unprovability, the Henkin sentence asserts its own provability.
It is in fact provable.

I thought the natural translation of that to simultaneous proof search would be:

$$\eta \leftrightarrow \Box \eta \prec \Box \lnot \eta$$

This sentence asserts its proof comes before the proof of its negation.
You can also write a tricky sentence that asserts that its negation comes first; that's [Rosser's trick](https://en.wikipedia.org/wiki/Rosser%27s_trick).
But this is the friendly version, just like the Henkin sentence is the friendly version of the Gödel sentence.

But unlike the Henkin sentence, $\eta$ is not provable.
At least, I don't think so.
My decider is for a weakened logic, so I'm sure when something's a theorem, but not quite sure when it's not.

I got the form of the Parikhian FairBot from [a paper called "Provable Fixed Points", by de Jongh and Montagna](https://doi.org/10.1002/malq.19880340307).
The Henkin sentence is a provable fixed point, meaning: $H$ is the fixed point of $f(x)=\Box x$, and you can prove $H$.
de Jongh and Montagna start with an example of a provable fixed point in the proof comparison logic:

$$\Pi \leftrightarrow \Box \Box \Pi \prec \Box \Pi$$

They refer to this as "Parikh's trick", so I've called the sentence $\Pi$, for $\Pi\text{arikh}$.
$\Pi$ is provable.

It wasn't obvious how to turn this into a bot that plays another player, but I just messed around with it in the decider until I got self-cooperation.
