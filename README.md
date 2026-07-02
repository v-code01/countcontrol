# countcontrol

Ask a small model to "list exactly 20 animals" and it will happily give you fifty, many of them
repeats. This measures how well two instruction-tuned models (Qwen2.5 1.5B and 0.5B) control the
*number* of items they output, and shows that a single trick - numbering the items - almost
completely fixes it. Ground truth is the requested integer, counted in Python, no judge.

The headline: **without an explicit counter, models lose track of how many items they have
produced and run away - overshooting a requested 20 by tens of items and duplicating up to 44%
of them - and simply numbering the list fixes it almost completely.** This is the counting
analog of keeping a running sum: externalizing the count as a small piece of state is what makes
step-by-step help, exactly as it does for arithmetic and unlike sorting, where the state to carry
is the whole answer.

## Method

- Ask "List exactly K <category>" for K in {3, 5, 8, 12, 16, 20} over ten everyday categories,
  chosen deterministically per slot so every model and condition asks the same thing.
- Two conditions: **plain** ("reply with only a comma-separated list") and **numbered** ("number
  each item 1., 2., 3., ..."), which forces the model to write a running count.
- The reply is parsed to items (robust to commas, one-per-line, numbered markers, and a trailing
  sentence) and scored exactly against K. We also record the **signed count error** (over or
  under), the **duplicate rate**, and the **frontier** (largest K hit at >=0.5 accuracy).
- Greedy decoding, both models, n=40 per cell.

## Pre-registered prediction

Written down before the full run (a pilot up to K=12 showed a size gap):

> (1) Exact-count following degrades as K grows. (2) The smaller model's frontier is shorter and
> it systematically UNDERCOUNTS and duplicates. (3) Numbering the items extends the frontier,
> because an externalized running count is a small piece of state - consistent with the
> arithmetic result and unlike sorting.

Predictions 1 and 3 held (3 emphatically). **Prediction 2 was half wrong**: the failure at high
K is not undercounting but the opposite - runaway *overcounting*. The pilot only reached K=12,
where the count is near target; pushing to K=20 revealed that the models blow past the target,
which is reported here rather than smoothed over.

## Results (n=40 per cell)

Exact-count accuracy by requested count K, and the frontier:

```
1.5B      K=3   K=5   K=8   K=12  K=16  K=20   frontier
plain     1.00  1.00  1.00  0.65  0.57  0.12     16
numbered  1.00  1.00  1.00  1.00  1.00  1.00     20

0.5B      K=3   K=5   K=8   K=12  K=16  K=20   frontier
plain     1.00  1.00  0.72  0.80  0.05  0.07     12
numbered  1.00  1.00  1.00  0.90  0.97  1.00     20
```

Plain-condition mean signed count error (positive = overshoot) and duplicate rate at K=20:

| model | signed error @K20 | duplicate rate @K20 | numbering effect | McNemar (numbered vs plain) |
|-------|------------------:|--------------------:|------------------|-----------------------------|
| 1.5B  | +28.6             | 0.19                | frontier 16 -> 20 | rescue 66 vs sabotage 0, p=3e-20 |
| 0.5B  | +45.7             | 0.44                | frontier 12 -> 20 | rescue 94 vs sabotage 5, p=2e-22 |

Full numbers in `bench_results/frontier.md`.

## What this shows

1. **Plain count control breaks down with K.** Both models are perfect for short lists, but the
   1.5B's frontier is 16 and the 0.5B's only 12; past that, accuracy collapses.
2. **The failure is runaway overcounting, not undercounting.** Asked for 20, the 1.5B returns
   about 49 and the 0.5B about 66, and by K=20 nearly half the 0.5B's items are duplicates. With
   no way to track how many it has already written, the model keeps going and repeats itself.
3. **Numbering fixes it almost completely.** Forcing a numbered list moves both models' frontier
   to 20, with a near-total rescue asymmetry (66 to 94 fixed, 0 to 5 broken, McNemar p about
   1e-20). The explicit "1., 2., 3." is a running counter the model can read back.
4. **It confirms a theory of when step-by-step helps.** Across these studies, externalizing the
   intermediate state helps when that state is small: a running sum for arithmetic, a running
   count here. It does not help sorting, where the intermediate state is the whole list. Counting
   your own output is a scalar-state problem, so the counter is exactly the right crutch.

## Limitations and falsifiers

- Two model sizes, one instruction template per condition, everyday categories, greedy decoding,
  n=40 per cell. Not a claim about larger models or other output constraints.
- The item parser is unit-tested on comma, one-per-line, numbered, and trailing-sentence replies;
  the count is exact given the parse.
- **Falsifier:** if numbering had not helped, the externalized-count claim would fail. It moves
  both frontiers to the top of the tested range with p about 1e-20.
- **Falsifier:** if the high-K error had been an undercount, the runaway-overcount claim would
  fail. Signed error is +28.6 and +45.7 at K=20.
- The adversarial pass that tried to refute each claim is in `REVIEW.md`.

## Reproduce

```bash
./scripts/gate.sh                 # ruff + mypy --strict + pytest + ASCII + independent verify
./reproduce.sh 8081 8082          # rerun both models against two OpenAI-compatible endpoints
```

`tools/verify.py` recomputes the frontiers, the signed error, the duplicate rate, and the paired
numbered-vs-plain McNemar straight from the raw JSONL, sharing no code with the analysis, and the
ship gate runs it.

## Layout

```
src/cnt.py           deterministic categories + robust list parser + count/duplicate/frontier
tests/test_cnt.py    7 unit tests, including tricky list parses and duplicates
tools/run_sweep.py   count K x condition (plain/numbered) output-count sweep
tools/analyze.py     accuracy by K, frontiers, signed error, duplicate rate, numbering effect
tools/verify.py      independent recompute of the headline claims (in the gate)
bench_results/       frontier.md + curve.json
claims.toml          every claim tied to its evidence
REVIEW.md            adversarial refutation attempt
```

MIT licensed.
