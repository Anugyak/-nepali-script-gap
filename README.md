# How well do LLMs read Nepali as people actually write it?

I set out to show that benchmarks overstate how well language models handle Romanized
Nepali, because benchmark Romanization is tidy and nobody writes that way. I wrote 193
reading-comprehension questions in the Romanized Nepali I actually use, expecting models
to do worse on them.

They did better. Qwen2.5-7B scored 52.8% on my text against 34.2% on the benchmark's
Romanization of the same questions, a gap of +18.7 points (95% CI [+10.4, +26.9]). Three
of the four models I tested showed the same thing.

The script gap itself is real and large. Every model I tested loses 35 to 46 points moving
from English to Devanagari, and another 9 to 18 points moving from Devanagari into
Romanized text. But the part of it I attributed to "messy" writing turned out to be
something else.

## Setup

Four open instruction-tuned models, from 1.5B to 7B parameters:

- Qwen2.5-1.5B-Instruct
- Gemma-2-2B-it
- Llama-3.2-3B-Instruct
- Qwen2.5-7B-Instruct

Each one answers the same 800 Belebele questions in four written forms (English,
Devanagari Nepali, Belebele's Romanized Nepali, and that Romanization with texting-style
spelling noise), then a 193-question subset in three more forms I built (my natural
Romanized, the same with English glosses stripped, and my text machine-transliterated
back into Devanagari).

Scoring reads the next-token logits for A, B, C and D and takes the highest, so there is
no answer text to parse. Chance is 25%.

All four models ran unquantized in bfloat16 on one A100, so the size comparison is not
confounded by quantization. Details are in [docs/METHOD.md](docs/METHOD.md).

## The script gap

Accuracy on the 800-question test split:

| Model | English | Devanagari | Romanized | Romanized + noise |
|---|---|---|---|---|
| Qwen2.5-7B | 92.4 | 49.6 | 36.6 | 35.5 |
| Gemma-2-2B | 84.6 | 49.5 | 31.9 | 31.2 |
| Llama-3.2-3B | 84.0 | 44.4 | 35.2 | 35.6 |
| Qwen2.5-1.5B | 80.8 | 35.2 | 33.2 | 33.0 |

![Accuracy by written form](figures/main_accuracy.png)

English to Devanagari costs between 35.1 and 45.5 points depending on the model, and every
confidence interval sits far from zero. Devanagari to Romanized costs another 9.1 to 17.6
points for three models.

The fourth, Qwen2.5-1.5B, only drops 2.0 points there, CI [-2.2, +6.2]. It scores 35.2%
in Devanagari and 33.2% in Romanized, close to the floor in both, so there was never much
room for a gap to show.

## My messier Romanization scored higher

On the 193 questions I rewrote:

| Model | English | Devanagari | Belebele Romanized | My Romanized | Glosses removed | Transliterated back |
|---|---|---|---|---|---|---|
| Qwen2.5-7B | 93.3 | 46.6 | 34.2 | 52.8 | 47.7 | 48.2 |
| Llama-3.2-3B | 86.5 | 42.5 | 36.8 | 43.0 | 37.3 | 39.9 |
| Gemma-2-2B | 82.4 | 45.6 | 30.6 | 40.4 | 38.3 | 37.3 |
| Qwen2.5-1.5B | 79.3 | 36.3 | 32.1 | 43.0 | 39.4 | 40.4 |

![Accuracy on the human-written subset](figures/human_accuracy.png)

My Romanization beats Belebele's for all four models: +18.7 for Qwen2.5-7B, +10.9 for
Qwen2.5-1.5B, +9.8 for Gemma, and +6.2 for Llama. The first three exclude zero; Llama's
CI is [-2.6, +14.5] and does not.

I think the reason is visible in the text itself. Here is a passage from my version:

> Birmingham Crown Court ma trial vayo ra August 3 ma sakiyo. Jo manche scene ma arrest
> vayeko thiyo, usle chahi aakraman gareko kura lai swikar garena...

When I write Nepali in Latin script I keep English words in English, because that is how
the words arrive in my head. *Birmingham Crown Court*, *trial*, *arrest*, *scene*. Belebele's
`npi_Latn` is a mechanical transliteration of formal written Nepali, so those same words
come through as Romanized Nepali and a model has nothing it recognizes to hold onto.

The English words act as a lifeline, so the habit that makes my writing less standardized
is the same one that makes it legible to a model trained mostly on English.

That leaves my original framing backwards. On this evidence a clean-Romanization benchmark
is harsher than real usage, at least for the educated, English-adjacent Nepali I write.
Someone writing with fewer English loanwords would likely produce a different result, and I
cannot test that with one writer's text.

## Transliterating first does not help

The obvious fix for a script gap is to convert Romanized text into Devanagari before the
model sees it. I tried that with Qwen2.5-7B as the transliterator.

It made things slightly worse for every model: -2.6, -3.1, -3.1 and -4.7 points. Every
confidence interval crosses zero, so the effect is indistinguishable from none.

The quality numbers say why. 14 of 193 passages (7%) came back less than 70% Devanagari,
seven had repetition loops, and the worst case converted almost nothing:

> Mr. Rudd ले Kyoto climate accord मा sign garne decision गरेपछि America...

The instruction said to keep English words in English, and on heavily code-mixed input the
model could not decide where Nepali ended and English began, so it left much of both
alone. The failures cluster exactly on the passages where transliteration would have
mattered most. A dedicated transliterator like IndicXlit would be the fair comparison and
I have not run it.

Qwen2.5-7B is both the transliterator and one of the four models being evaluated, so its
own row is partly a self-consistency check. The other three rows are clean and they agree.

## Scale helps English and Devanagari, not Romanized

Qwen2.5 at 1.5B and 7B gives a controlled comparison inside one model family and
tokenizer. Going from 1.5B to 7B:

| Form | Gain | 95% CI |
|---|---|---|
| Devanagari | +14.4 | [+10.1, +18.5] |
| English | +11.6 | [+9.1, +14.2] |
| Romanized | +3.4 | [-0.6, +7.2] |
| Romanized + noise | +2.5 | [-1.5, +6.2] |

The difference in those gains is itself significant: English gains 8.2 points more than
Romanized does, CI [+3.6, +13.2], and Devanagari gains 11.0 points more, CI [+5.6, +16.6].
Scaling buys you very little on Romanized Nepali. Both models ran unquantized at the same
precision, so the difference comes from size alone.

## Spelling noise changed nothing

I built a noisy variant by applying the substitutions people actually make when texting:
`chh` to `x`, dropped long vowels, `sh` to `s`. The effect on accuracy was between -0.4 and
+1.1 points, every CI crossing zero.

That says more about the floor than about noise tolerance. The models score 31.9% to 36.6%
on clean Romanized text when chance is 25%, so there were only a few points left for the
noise to take.

The noise rules also corrupt English proper nouns, turning *British* into *Britis*, which a
real texter would not do. So the condition was harsher than reality and still changed
nothing.

## What Nepali costs in tokens

Tokens needed per question, relative to the same question in English:

| Model | Devanagari | Romanized |
|---|---|---|
| Qwen2.5 (both sizes) | 4.44× | 1.88× |
| Llama-3.2-3B | 2.59× | 1.88× |
| Gemma-2-2B | 2.12× | 1.69× |

A Nepali speaker using Qwen pays roughly four and a half times as much context, and money,
for the same question in their own script. Gemma's tokenizer handles Devanagari about twice
as efficiently as Qwen's.

![Token ratio against accuracy](figures/token_ratio_vs_accuracy.png)

I tested whether token cost predicts accuracy and could not show it. Across forms the
Spearman correlation runs from -0.20 to -0.40 over only four points per model, far too few
to mean anything. Within forms, a per-question logistic fit found no significant
relationship in any of the six forms tested. So the token penalty stands on its own as a
cost to Nepali speakers, with no evidence that it drives the accuracy drop.

## The dataset

`data/human_filled.csv` holds 193 questions across 100 Belebele passages, rewritten by me
in the Romanized Nepali I use day to day. The English and Devanagari columns are Belebele's,
unchanged, so every question stays parallel across all forms.

I wrote the passages before seeing any model output, and I did not go back and adjust them
once results came in. While writing I sometimes put an English word in brackets after a
Nepali one, like *jatilata (complexity)*. That is a habit from explaining things in writing,
not from texting, and it can leak the answer when an option contains that same English word.
So there is a gloss-stripped variant too. Removing them costs 2.1 to 5.7 points; only
Llama's drop excludes zero.

See [data/README.md](data/README.md) for the column layout and how I wrote it.

## Limitations

The natural-Romanized finding rests entirely on how I personally write Nepali, which is
educated, Kathmandu-inflected and heavy on English loanwords. A different writer would
plausibly reverse it.

The 193 questions come from 100 passages, so questions sharing a passage are not
independent. Comparisons are paired by question, which handles part of that, but the
effective sample is smaller than 193.

All four models are small, so nothing here says how frontier models handle Romanized
Nepali, and I only tested zero-shot prompting. Few-shot might close some of the gap.

As the script gets harder the models drift toward positional guessing. Gemma picks option A
on 23% of English questions and 11% of Romanized ones, while option C climbs from 28% to 38%.

## Reproducing this

The notebook runs end to end on Colab. On an A100 the whole thing takes two to three hours,
most of it the sequential transliteration step.

1. Open `notebooks/nepali_script_gap.ipynb` in Colab and pick an A100 or L4 GPU.
2. Add a Colab secret named `HF_TOKEN` with a Hugging Face read token, and accept the
   licences for `google/gemma-2-2b-it` and `meta-llama/Llama-3.2-3B-Instruct`.
3. Put `data/human_filled.csv` in your Drive at `MyDrive/nepali_project/human_filled.csv`
   before running section 2, since the dev/test split is frozen on the first run and has to
   keep those passages out of dev.
4. Run all. Every form checkpoints to Drive as it finishes, so a disconnect costs at most
   one form.

`notebooks/nepali_script_gap_outputs.ipynb` is the same notebook with the outputs from the
run that produced these numbers, if you want to read it without a GPU.

To check the numbers in this README against the committed results without running anything:

```
python3 scripts/analyse_results.py results
```

It needs nothing beyond the standard library.

## Layout

```
data/        the 193-question dataset and its datasheet
results/     every output file from the run, 26 of them
figures/     the three charts
notebooks/   the notebook, clean and as-run
scripts/     analysis and a Drive-based run monitor
docs/        method notes
```

## Licences and credit

Code is MIT. The dataset and results are CC BY-SA 4.0, because they derive from
[Belebele](https://huggingface.co/datasets/facebook/belebele) (Bandarkar et al., ACL 2024),
which is CC BY-SA 4.0. See `LICENSE` and `LICENSE-DATA`.

The Belebele paper describes how `npi_Latn` was built. NepaliXlit is the dedicated
transliterator I would use for a proper version of the section above.
