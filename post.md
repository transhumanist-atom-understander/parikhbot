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

I'm writing to report a dead end that looked promising at first but supported the pessimistic perspective.
I made something just like FairBot from the original tournament, but in the language of simultaneous search.

It's not just that it behaves like FairBot in matches.
It also has precisely the property of modal agents I wanted to avoid: a proof search either finds the "I should cooperate" statement or runs forever.
I still don't have a bot where simultaneous proof search works like I want, finding the "I should cooperate" statement to cooperate and the "I should defect" statement to defect, terminating in either case.

Even if this is not what I'm looking for, at least I had the tools to characterize it.
I used [an extension of provability logic that talks about orderings of proofs](https://doi.org/10.1016/0003-4843(79)90017-2), which is what I need to answer what's proved first in a simultaneous search.
All the results were found by playing around with [a vibecoded decider for this logic](https://github.com/transhumanist-atom-understander/decide-provability).
You can see the sentences decided in [the git repo for this post](https://github.com/transhumanist-atom-understander/parikhbot).

## Defining the simultaneous search FairBot

The original FairBot's definition was: cooperate if there's a $\mathrm{PA}$ proof my opponent cooperates, defect otherwise.
It cooperates with CooperateBot (an unconditional cooperator).
It defects against DefectBot, but needs $\mathrm{PA}+1$ to prove the nonexistence of the proof it's looking for.
It cooperates against another FairBot.

The simultaneous search FairBot, I'll call a Parikhian FairBot.
I'll explain "Parikhian" later, but I call it a FairBot because it cooperates with CooperateBot, defects on DefectBot (proved with $\mathrm{PA}+2$), and cooperates with another instance of itself.

Or, rather, it does not cooperate with DefectBot.
The distinction between defection and noncooperation becomes important in simultaneous proof search, and I'll discuss it more later.

The Parikhian FairBot cooperates if and only if it finds a proof that there's a proof of its opponent's cooperation, before it finds a proof of its own cooperation.

Hard to read?
Let's slow down.
I'm the FairBot.
I search through proofs, looking for either "I should cooperate" or "I should defect".
"I should cooperate" is not "my opponent cooperates", as in the original FairBot, but "there exists a proof my opponent cooperates".
And I defect when I see a proof of my own cooperation!

This "proof there's a proof" gets easier when we use the modal logic notation.
$X$ means the Parikhian FairBot cooperates, $Y$ mean its opponent cooperates.
$X$ iff there's a proof of $\Box Y$ before a proof of $X$.

In the literature on ordering proofs, there's a notation $\Box A \prec \Box B$, meaning there's a lower-numbered proof of $A$ than $B$.
In that notation:

$$X \leftrightarrow \Box\Box Y \prec \Box X$$

## The defection condition never triggers

If I prove I cooperate, I immediately defect?
Weird, but familiar... is that just [the chicken rule](https://www.lesswrong.com/posts/Bj244uWzDBXvE2N2S/a-model-of-udt-with-a-halting-oracle)?
I never understood that.

But that never happens.
It would require an inconsistency in $\mathrm{PA}$.
That's why this is really just like FairBot: a search either finds "I should cooperate" or runs forever.

The original paper on modal agents interprets this as defection.
But in my simultaneous proof search setting, I wanted defection to mean proving the "I should defect" sentence.
So by that new criterion, the Parikhian FairBot never defects, just cooperates or loops.

## Simpler variants

I can't just replace $\Box\Box Y$ with $\Box Y$, or it doesn't cooperate with itself.

And I thought, if we never find $X$ first in the search, can I just replace $\Box X$ with $\Box \bot$?
The answer is yes, without a change in behavior.

## Where this came from

I took the form for this FairBot straight from [a paper called "Provable Fixed Points", by de Jongh and Montagna](https://doi.org/10.1002/malq.19880340307).
They discuss "Parikh's trick", involving a sentence I call $\Pi$, such that

$$\Pi \leftrightarrow \Box \Box \Pi \prec \Box \Pi$$

$\mathrm{PA}$ proves $\Pi$.
Just like the Henkin sentence $H \leftrightarrow \Box H$, a provable fixed point in ordinary provability logic.
By "provable fixed point" I just mean it's a fixed point of $f(x) = \Box x$, and you can prove it.

Cooperation of FairBot against an identical copy is a Henkin sentence, so this seemed like a natural place to start for a FairBot in simultaneous proof search.

Actually, what really seemed natural was to start with the fixed point $\eta \leftrightarrow \Box \eta \prec \Box \lnot \eta$, but that doesn't seem to be provable.
(I'm sure of theorems but not nontheorems, because my decider is for a weakened logic.)
