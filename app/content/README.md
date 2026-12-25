# App content

`phrase_pool.json` is the one shared pool of exactly 100 quotes by U.S. presidents that every
celebrity profile reads (owner decision, Dec 8, 2026; replaced the earlier 29-phrase mixed pool).
Each entry has a `rank` (1 = most recognized by the general public, 100 = least; our estimate, not
survey data). `celebrity_bank.json` is the committed 44-profile deck of very recognizable, often-imitated celebrities
(31 men / 13 women; narrowed from 1,000 on Dec 25, 2026, keeping each profile's voice-style data):
names, heuristic voice-style profiles (`style_rubric`, `delivery_profile`) and, for each profile, a
pointer to one pool quote (`phrase.pool_id`, with the text, attribution and rank copied in). There is
no audio here. If the bank is missing, the app falls back to the current week's three challenge profiles.

## Phrase pool rules

- Allowed: quotes by U.S. presidents only, preferring official addresses and remarks (U.S. federal
  government works, 17 U.S.C. 105). A few lines said before or outside the presidency are included
  only because they were published before 1931 (basis "age").
- Excluded: nursery rhymes, proverbs, movie, TV and song lines, non-president officials (such as
  Neil Armstrong), campaign speeches, books, private remarks, Martin Luther King Jr.'s "I Have a
  Dream" (estate copyright) and anything uncertain. `tests/test_phrase_pool.py` enforces this.
- Modern, readable wording. Each quote takes roughly 5 to 21 seconds to say and makes sense on its own.
- Every entry has `author`, `work`, `year`, `date`, a one-line `source`, `source_url`, a `public_domain_basis`
  note, a `rank` and a `verification` note. Texts were checked word for word against the cited source
  (`docs/presidential-pool-verification.json`).
- A quote is never assigned to the person who said it, and quotes are never attributed to the celebrity.

## Changing the pool

Edit `phrase_pool.json`, then run `python scripts/assign_pool_phrases.py`. It re-maps every
profile and this week's challenge onto the pool (5 to 21 seconds at the profile's pace; with 44 profiles each gets
the best-ranked quote not yet taken, this week's three pinned) without touching any voice-style data. `tests/test_phrase_pool.py`
checks size (exactly 100), unique ranks 1..100, attribution to a president, exclusions and that every profile resolves to a pool phrase.
`delivery_profile` ranges are estimates, not measured.

Do not put recordings, photos, or secrets here.
