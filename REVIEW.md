# Adversarial review

An attempt to refute each headline claim before publishing. Every objection I could construct
is listed with how the data answers it. Claims that survived are the ones reported.

## Claim A: plain count control fails by runaway overcounting

- **"Your parser miscounts, so the overcount is an artifact."** The parser is unit-tested on
  comma lists, one-per-line lists, numbered lists, and lists with a trailing sentence, and it
  strips numbering and trailing punctuation. If it over-counted spuriously, short lists (K=3-8)
  would show it too - instead those are exact, and the overcount appears only as K grows, which
  tracks the model actually emitting more items. The duplicate rate is computed on the same
  parsed items and rises in lockstep.
- **"max_tokens scales with K, so the model just fills the budget."** The budget is 16*K, far
  more than needed for K items, so the model is not truncated into the right count; it chooses to
  keep listing. And the numbered condition uses the same budget yet stops at K, so budget is not
  what drives the overcount.
- **"Duplicates should not count as items."** They are the finding: when the model loses track it
  repeats itself, so counting raw emitted items (including repeats) is exactly what measures the
  loss of count control. The duplicate rate is reported separately so both views are visible.

## Claim B: numbering fixes it

- **"Numbering just changes the parser's job."** The numbered parser reads the "N." markers, but
  the model still has to emit exactly K of them; it could number 1..50 and it does not. The
  rescue is at the item level (66 to 94 questions fixed, 0 to 5 broken), not a parsing change -
  and the plain and numbered conditions are the same questions, paired.
- **"Maybe numbering just makes the model try harder."** The mechanism is specific: the running
  "1., 2., 3." is a counter the model reads back, which is why it stops at K. That it works far
  better than the plain instruction (which also says 'exactly K') is the evidence that the counter
  itself, not the emphasis, is what helps.

## Claim C: it confirms the state-size account of when step-by-step helps

- **"You are fitting a story across studies."** The account makes a falsifiable prediction:
  externalizing helps when the carried state is a scalar. Counting is scalar-state, so numbering
  should help - and it does, strongly. Sorting is whole-list-state, and a companion study shows
  step-by-step does not help there. The two results are consistent with one rule, not two ad hoc
  ones.

## Confounds checked

- Categories chosen deterministically per slot: every model and condition asks the same thing,
  so plain-vs-numbered and model-vs-model are paired.
- Ground truth is the requested integer; exact count; no judge.
- Greedy decoding, temperature 0, fixed seed: outputs are deterministic.
- The overcount is not a truncation artifact (budget exceeds need) and not a parser artifact
  (short lists are exact).

## What this does NOT claim

- Not that models cannot count at all - they control short lists perfectly; the frontier and the
  overcount describe where and how it breaks.
- Not that numbering fixes every output constraint - only the count-of-items constraint, which is
  a scalar-state problem.
- Not a claim about larger models or other instruction formats.
