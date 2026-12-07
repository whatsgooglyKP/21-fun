# App content

`phrase_pool.json` is the one shared pool of 29 short, widely known, public-domain phrases that every
celebrity profile reads (owner decision, Dec 7, 2026). `celebrity_bank.json` is the committed
1,000-profile deck (436 women / 564 men): names, heuristic voice-style profiles (`style_rubric`,
`delivery_profile`) and, for each profile, a pointer to one pool phrase (`phrase.pool_id`, with the
text and attribution copied in). There is no audio here. If the bank is missing, the app falls back
to the current week's three challenge profiles.

## Phrase pool rules

- Allowed: nursery rhymes, traditional proverbs and sayings, famous US federal government speech
  lines (works of federal officials in their official duties, 17 U.S.C. 105, such as JFK, FDR,
  Reagan, Eisenhower, NASA's Neil Armstrong), and works published long enough ago to be in the US
  public domain (Lincoln, the Declaration of Independence, Emma Lazarus, Theodore Roosevelt, Frost).
- Excluded: Martin Luther King Jr.'s "I Have a Dream" (King estate copyright), movie, TV and song
  lyrics, Shakespeare and King James archaic text, and anything with a living rights holder.
- Modern, readable wording (thee/thou/thy/hath/doth/'tis/ere/wherefore are test-enforced). Each
  phrase takes roughly 5 to 21 seconds to say and makes sense on its own.
- Every entry has `author`, `work`, `year`, a one-line `source` ("Author, Work, Year (public domain)"),
  a `public_domain_basis` note and a `verification` note. Most texts were checked word for word
  against the cited source text. Proverbs have no single source text.
- A speech is never assigned to the person who gave it, and phrases are never quotes attributed to
  the celebrity.

## Changing the pool

Edit `phrase_pool.json`, then run `python scripts/assign_pool_phrases.py`. It re-maps every
profile and this week's challenge onto the pool (5 to 21 seconds at the profile's pace, spread
evenly, this week's three pinned) without touching any voice-style data. `tests/test_phrase_pool.py`
checks size (25 to 35), attribution, exclusions and that every profile resolves to a pool phrase.
`delivery_profile` ranges are estimates, not measured.

Do not put recordings, photos, or secrets here.
