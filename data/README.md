# The dataset

193 reading-comprehension questions across 100 passages, written in the Romanized Nepali I
use when I text and take notes. Each row stays parallel with Belebele, so the same question
exists in English, Devanagari, Belebele's Romanization and mine.

## Columns

| Column | Source |
|---|---|
| `qid` | Belebele link plus question number, unique per row |
| `link` | the Wikinews URL the passage came from; rows sharing a link share a passage |
| `english_passage`, `english_question`, `english_a1`–`a4` | Belebele `eng_Latn`, unchanged |
| `devanagari_passage`, `devanagari_question`, `devanagari_a1`–`a4` | Belebele `npi_Deva`, unchanged |
| `natural_passage`, `natural_question`, `natural_a1`–`a4` | written by me |

The answer key lives in Belebele and is not duplicated here. The notebook looks it up by
`qid`, which also guarantees the correct option stays in the same position across every
form.

Only the first row of each passage group carries `natural_passage`; the loader fills it
down across rows sharing a `link`. There are 100 passages and 193 questions, so most
passages have two questions.

## How I wrote it

I worked from the English and Devanagari versions side by side and wrote what I would
actually type: no diacritics, and English words left in English wherever that is how I
would say them.

I left my own spelling inconsistent on purpose. If I wrote *cha* in one passage and *xa* in
another, it stayed that way, since normalizing it would have defeated the point. I also
wrote everything before running any models and did not revise after seeing results.

One habit I did not notice until later: I sometimes gloss a less common Nepali word with
the English in brackets, like *jatilata (complexity)*. That comes from writing to explain,
not from texting, and it can hand a model the answer when an option contains the same
English word. The notebook builds a gloss-stripped variant for that reason, removing only the brackets
whose contents all appear in the English original, so Nepali-language asides, numbers and
abbreviations survive. There are 425 bracketed segments in total.

## Known limits

This is one writer. My Nepali is Kathmandu-inflected, educated, and mixes in a lot of
English. Someone writing with fewer loanwords, or in a different regional register, would
produce text that models likely handle worse, and the main finding in the README might not
survive that.

Questions from the same passage are not independent. 193 questions come from 100 passages.

The passages are news text from Wikinews via FLORES, so the subject matter is formal even
when my phrasing is not. Nobody texts about Birmingham Crown Court proceedings.

## Licence

CC BY-SA 4.0, inherited from Belebele. If you build on this, the same licence applies to
what you build. Full notice in `../LICENSE-DATA`.
