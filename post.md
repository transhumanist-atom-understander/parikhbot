I like the idea of "open source game theory", where programs play one-shot games with access to each other's source code.
MIRI ran [a prisoner's dilemma tournament](https://arxiv.org/abs/1401.5577) between bots that decide whether to cooperate or defect based on what they can prove about the other player's actions.

Personally I would say the results were a disappointment, both because of the weird form of their best-performing player PrudentBot, and the weird behavior of [Modal UDT](https://www.lesswrong.com/posts/5bd75cc58225bf0670374ed6/an-implementation-of-modal-udt), the decision theory of the same general form as the bots.
But I'm not ready to give up on proof-based agents.

Maybe the problem is not proof-based bots, but the "modal agents" used in the MIRI paper, which are of a specific form.
We could say each bot corresponds to a different formalization of "I should cooperate".
The algorithm is: cooperate if there's a proof of "I should cooperate" in $\mathrm{PA}$, defect otherwise.
That "otherwise" branch requires establishing the nonexistence of the proof, possibly in a stronger system than $\mathrm{PA}$.

My thought was instead a simultaneous proof search.
Search through all proofs, and stop when you hit a proof of either "I should cooperate" or "I should defect".
Act on whichever comes first.

When I explained this idea to [Vivek Hebbar](https://www.lesswrong.com/users/vivek-1), he was pessimistic.
His intuition was that I would just end up reproducing the same bots.

Now I have my first bit of progress to report, but it supports the pessimistic perspective.
It's just a simultaneous-search version of FairBot, from the original tournament.
It's also weird-looking and not what I expected, so I hope we can make some sense of it.

All the results were found by playing around with a vibecoded decider for [the logic of what's proved before what](https://doi.org/10.1016/0003-4843(79)90017-2).
You can see the sentences decided in [the git repo for this post](https://github.com/transhumanist-atom-understander/parikhbot).

## The original FairBot and the simultaneous search FairBot

The original FairBot's definition was: cooperate if there's a $\mathrm{PA}$ proof my opponent cooperates, defect otherwise.
It cooperates with CooperateBot (an unconditional cooperator).
It defects against DefectBot, but needs $\mathrm{PA}+1$ to prove the nonexistence of the proof it's looking for.
It cooperates against another FairBot.

The simultaneous search FairBot, I'll call a Parikhian FairBot.
I'll explain "Parikhian" later, but it's a FairBot because it cooperates with CooperateBot, defects on DefectBot, and cooperates with another instance of itself.

The Parikhian FairBot cooperates if and only if it finds a proof that there's a proof of its opponent's cooperation before it finds a proof of its own cooperation.

Breaking that down.
Searching through proofs for either "I should cooperate" or "I should defect".
"I should cooperate" is not "my opponent cooperates", as in FairBot, but "there exists a proof my opponent cooperates".
And "I should defect" is its own cooperation!

In the modal logic notation.
$X$ is the Parikhian FairBot cooperates, $Y$ is its opponent cooperates.
$X$ iff there's a proof of $\Box Y$ before a proof of $X$.

In the literature on comparing proof lengths, there's a notation $\Box A \prec \Box B$, meaning there's a lower-numbered proof of $A$ than $B$.
In that notation:

$$X \leftrightarrow \Box\Box Y \prec \Box X$$

There's two weird things about this.
First: if I prove I cooperate, I immediately defect?
Weird, but familiar... is that just [the chicken rule](https://www.lesswrong.com/posts/Bj244uWzDBXvE2N2S/a-model-of-udt-with-a-halting-oracle)?
I never understood that.

The other... why two boxes?
With one you don't get self-cooperation.

## Where this came from

When the original FairBot plays against an exact copy of itself, we end up with the sentence "FairBot cooperates with itself, iff there's a proof that FairBot cooperates with itself".
Such a sentence asserting its own provability is sometimes called a Henkin sentence:

$$H \leftrightarrow \Box H$$

Whereas the Gödel sentence asserts its own unprovability, the Henkin sentence asserts its own provability.
It is in fact provable.

I thought the natural translation of that to simultaneous proof search would be:

$$\eta \leftrightarrow \Box \eta \prec \Box \lnot \eta$$

That is, a sentence that asserts its proof comes before the proof of its negation.
If a sentence asserts that its negation comes first, that's [Rosser's trick](https://en.wikipedia.org/wiki/Rosser%27s_trick), but this is the friendly version, just like the Henkin sentence is the friendly version of the Gödel sentence.

However, as far as I can tell $\eta$ is not provable.
(My decider is for a weakened logic, so I'm sure when something's a theorem, but not quite sure when it's not.)

I got the form of the Parikhian FairBot from [a paper called "Provable Fixed Points", by de Jongh and Montagna](https://doi.org/10.1002/malq.19880340307).
The Henkin sentence is a provable fixed point, meaning: $H$ is the fixed point of $f(x)=\Box x$, and you can prove $H$.
The example de Jongh and Montagna start with, though, is

$$\Pi \leftrightarrow \Box \Box \Pi \prec \Box \Pi$$

They refer to this as "Parikh's trick", so I've called it $\Pi$ for $\Pi$arikh.
$\Pi$ is provable.

It wasn't obvious how to turn this into a bot that plays another player, but I just messed around with it in the decider until I got self-cooperation.
