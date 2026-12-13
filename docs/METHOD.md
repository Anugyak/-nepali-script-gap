# Method

## Scoring

Each question becomes one chat-formatted prompt ending after the options, and the model
does a single forward pass. I read the logits for the next token and compare the scores for
A, B, C and D, taking the highest as the answer.

Letters can tokenize with or without a leading space, so both variants are scored and the
higher one is used. The notebook asserts that the four letters' token sets do not overlap.

Since nothing is generated, a model that would have rambled or refused still produces a
usable answer. Chance is 25%.

Scoring runs batched with left padding and corrected position ids. I checked batched
against one-at-a-time scoring and they agree to within 5e-5 in the logits.

## Splits

The 900 parallel Belebele questions are split once, with seed 0, into 100 dev and 800 test.
The split is by passage, so no passage appears in both halves, and all 100 passages I
rewrote are forced into test. It is frozen to `results/split.json` on the first run and
never regenerated.

Dev exists only to choose a prompt template. Every number in the README comes from test.

## Template selection

Four zero-shot layouts carry the same instruction and differ only in arrangement: options
after the question, instruction last, markdown sections, and a trailing `Answer:`. Each
model is scored on all four across the four Belebele forms on the dev set, and the best
mean accuracy wins. The choice is frozen per model in `results/frozen_templates.json` and
then used for every form that model sees.

Chosen: `t1_proposal` for Qwen2.5-1.5B, `t0_notebook` for Gemma-2-2B and Llama-3.2-3B,
`t2_instruction_last` for Qwen2.5-7B.

The appendix table is `results/dev_template_scores.csv`. For three of the four models the
templates finish within about a point of each other, so those picks are close to arbitrary.
Only Qwen2.5-7B shows a clear preference, about 4 points, which suggests the findings do
not hang on prompt formatting.

## Precision

Everything ran in bfloat16, unquantized, on a single A100.

This matters for the scale comparison. The notebook originally ran the 7B model in 4-bit
NF4 because it was written for a T4, which would have confounded the 1.5B-to-7B comparison
with quantization damage. On an A100 there is enough memory to skip that, so both Qwen
models are at identical precision and the H6 result is clean.

The notebook detects the GPU and adapts: bfloat16 and unquantized where supported,
otherwise float16 with Gemma-2 in float32, which is the workaround for its float16 overflow,
and 4-bit for the 7B. On a T4 you get the old behaviour and should treat H6 with suspicion.

## Statistics

Every comparison is paired: same model, same question, two written forms. The reported
interval is a 95% paired bootstrap over question-level differences, 2000 resamples, seed 0.
A difference counts only when its interval excludes zero.

36 comparisons were run, 19 of which are significant. I have not corrected for multiple
comparisons. For the headline results the effects are large enough that it would not change
the conclusions, but the marginal ones, particularly the gloss effect, should be read with
that in mind.

## Transliteration

Qwen2.5-7B converts each passage, question and option separately, greedily. Qwen's
generation config sets `repetition_penalty=1.1`, which still applies with sampling off, so
it is explicitly disabled; an earlier cache built with it on was discarded.

The token budget is six times the input length, capped at 2048. Anything hitting its cap
retries once at double the budget and is flagged if it still truncates. Nothing truncated in
the final run.

Output is cached to Drive after every question, so an interrupted run resumes where it
stopped.

## What went wrong

Colab dropped the session twice during the transliteration step. The first version of that
code only wrote its cache after all 193 questions finished, so both disconnects threw away
roughly twenty minutes of work each. I changed it to checkpoint per question and the third
attempt survived.

Before that, a smoke test run with a 10-question limit left `frozen_templates.json` behind.
The next full run saw templates already frozen and skipped re-selecting them, so templates
picked on 10 questions would have been used for the whole study. Re-running properly on 100
dev questions changed two of the four models' templates, which is a reasonable measure of
how meaningless a 10-question dev set is. I deleted everything except the split and started
the run again.

The A100 was unavailable after the second disconnect, so the transliteration and the
human-subset evaluation finished on an L4. Scoring is deterministic and the precision is
identical, so the results stay comparable. It was just slower.
