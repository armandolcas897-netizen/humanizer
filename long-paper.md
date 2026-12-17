# Detector pass

Use this pass on any text that may be run through an AI detector, at any length, after the 35 patterns in `SKILL.md`. The patterns remove word-level tells. This pass fixes the structure and the content, which is where flagged text usually fails.

L3 (report, don't explain), L4 (no invented reactions), and the fact sheet matter at every length, even 100 words. L1, L2, and L5 matter more as text grows past a few hundred words. The audit script needs at least 5 sentences.

## What detectors measure

AI detectors such as GPTZero mostly do not look for stock words. They score two things across the whole document:

- **Perplexity:** how predictable each word is, given the words before it.
- **Burstiness:** how much sentence length and structure vary.

A model that rewrites its own text keeps choosing the likeliest word and keeps an even pace, so swapping phrases barely moves the score. Long texts get flagged more because the even pace adds up over thousands of words. Drafting section by section repeats one template in every section.

Detectors also flag real human writing. No tool can guarantee a result.

## L1. Sentence length that does not match the writer

**Problem:** The rhythm belongs to the model, not the writer. Generic advice such as "add short sentences" can make a draft worse. One writer's measured papers averaged 21 to 25 words per sentence, with a third of sentences at 28 words or more and almost none under 9 words. A draft with 23% short sentences did not match that writer.

**Fix:** Measure the writer's own papers with `scripts/calibrate_profile.py`, then match the profile. Chain long sentences with *which*, *meaning that*, *as*, *such as*, and *while*. Split any sentence past about 45 words. Do not stack fragments for effect (§31).

## L2. Identical paragraph shape

**Problem:** Every paragraph runs claim, evidence, explanation, wrap-up, at about the same length.

**Fix:** Let paragraph size follow the point. Some paragraphs get two sentences, some seven. Open some with the evidence. End at least a third of paragraphs on a fact, with no "This shows..." sentence after it.

## L3. Explaining instead of reporting

**Problem:** The model interprets. It writes a conclusion, then a smooth sentence about what it means ("Health care used to be an argument about money. Now it is an argument about identity."). Each word is the most expected one, and the sentences hold abstractions where a source would hold a fact.

**Fix:** Report instead. Each sentence passes along something a source said: a number, name, date, bill, short quote, or finding. Stay close to the source's wording and repeat plain words instead of cycling synonyms. Use only details from the source or the user (see "Do not invent facts" in `SKILL.md`). Names, numbers, and quotes are the least predictable words, so they raise the score by themselves.

## L4. Invented personal reactions

**Problem:** Lines such as "I think this is the key idea" or "what bothers me most" are added to sound human. They are generic and predictable, and they make claims the writer did not make.

**Fix:** Leave opinion out unless the writer supplied it. End paragraphs on a fact, not a takeaway. Do not polish away the writer's real slips and quirks, and do not add fake ones.

## L5. Section templates

**Problem:** Drafting section by section gives each section the same opening move, the same internal order, and the same closing move.

**Fix:** Compare the first and last sentence of every section. If three or more match in shape, rewrite them so they differ.

## L6. Re-rewriting by the same model

**Problem:** Running the whole paper through another full rewrite pulls it back toward the statistical average. Detector scores often get worse.

**Fix:** Edit only the flagged spots. Do not paraphrase paragraphs that are already fine.

## Draft from a fact sheet

For a long paper, do not draft from general understanding. Build a fact sheet first. For each point, list the numbers, names, dates, short quotes, and the source of each, taken from the readings or notes. Then write sentences that report those items (L3).

In one informal test, a 413-word sample written this way from chapter notes scored as human on GPTZero. A first sample on the same topic, written from general understanding with generic transitions and added reactions, was flagged. One sample proves little, so test your own results.

## Ask for the writer's own material

A person's own rewrite passes because it holds their real choices. Before finalizing a long paper, ask for 3 to 5 plain sentences per major section in the writer's own words: a reaction, a local example, something that confused them. Work them in close to verbatim, including rough phrasing that fits the writer. Never invent these, and never polish them into formal prose.

## Calibrate and measure

Build a profile from 2 to 5 papers the writer wrote alone (at least 1,500 words in total). The script reads `.md`, `.txt`, `.docx`, and `.pdf` files. PDF support needs `pdftotext`.

```
python3 -I scripts/calibrate_profile.py --out my_profile.json paper1.docx paper2.pdf paper3.md
```

Then audit a draft against that profile:

```
python3 -I scripts/variation_audit.py draft.md --profile my_profile.json
```

The audit reports mean sentence length, the share of long and short sentences, paragraph-size spread, repeated openers, stock transitions, and wrap-up endings. Without `--profile`, it only checks for very even rhythm. Fix what it flags, then run it again.

Treat the numbers as guides. They do not predict any detector's score.
