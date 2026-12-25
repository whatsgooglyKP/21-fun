# ..2-1 fun

> **Parody. Not affiliated with or endorsed by anyone named.**

A standalone impressions game. Open the site, swipe a celebrity card, and perform the line **in your own voice**. You get 21 seconds, then the buzzer. The app scores your take, roasts you or cheers you on, and asks whether you want to post it. Only if you say yes does the take go to the public gallery, where people listen and vote. The leaderboard blends the AI score with the crowd and resets every week.

Free to play: no payments, tips, ads, or prizes.

## Live Demo

Play it live on Render: **[two1-fun.onrender.com](https://two1-fun.onrender.com)** (free-tier instance; if it has spun down from idle, wait ~30 seconds and refresh once).

## Try it locally

```bash
cd impressions-hotline
./scripts/start.sh
```

Then open http://127.0.0.1:8000 and allow the microphone when you record.

- **Generate** (home): a swipeable card, like a dating-app deck. Swipe left or tap Skip for a new name. Swipe right or tap Record to start the 3-2-1 countdown and a 21-second capture. The locked line stays on screen the whole time in plain white. Stop (or 2.5 s of quiet, or the 21 s cap) opens a Score It? / Do-Over screen; nothing is scored until you tap Score It?. Arrow keys work too.
- **Create Your Own** (`/create`): swipe through the 44 celebrities and lock one, swipe through the 100 presidential quotes (most recognized first) and lock one, then record. Scored with that celebrity's voice profile against that quote.
- **Challenge**: this week's three celebrities as cards, each with their own phrase and a source credit.
- **Gallery**: posted takes you can listen to, vote on, and report.
- **Leaderboard**: AI score blended with crowd votes, reset weekly.

The host lines use free local Piper TTS when those voices are on disk, and otherwise the browser's built-in speech synthesis. Scoring uses a deterministic local scorer unless you set an LLM key. Nothing here needs an account.

The Generate deck draws from the committed 44-celebrity bank at `app/content/celebrity_bank.json` (plus the weekly three). Override the path with `CELEBRITY_BANK`. If the file is missing or unreadable, the deck falls back to this week's three profiles.

## Status

This is a local MVP, tested on one machine with **no paid APIs and no spend**. A live production deploy has not been done.

| Piece | State |
|---|---|
| Swipeable Generate deck (touch, mouse, buttons, arrow keys) | Built and unit-tested |
| 21 s browser capture, countdown, buzzer | Built. Exercised by the web test suite (file upload) |
| Scoring (audio features, script accuracy, style, commitment) | Built. Runs locally for free |
| Hidden reference-clip grading (DTW) | Built. Tested only with **locally generated stand-in WAVs**. No celebrity audio is included |
| LLM style judge | Provider-agnostic (OpenAI / Anthropic / Gemini via HTTPS). **Mock by default** |
| Take transcription | Local faster-whisper (free, CPU), or none |
| Gallery, voting, report button, admin takedown, weekly leaderboard | Built and tested |

## Architecture

```mermaid
flowchart TD
    U[You, in the browser] -->|swipe or tap Record| R[3-2-1 countdown]
    R --> M[21-second MediaRecorder + buzzer]
    M -->|upload WAV/WebM| S[App server]
    S --> STT[Local speech-to-text]
    S --> F[Audio features: pace, pitch, energy, pauses]
    STT --> SA[Script accuracy vs locked phrase]
    F --> M2{Hidden reference clip?}
    M2 -- yes --> DTW[DTW vs reference contours]
    M2 -- no --> P[Delivery vs style profile]
    SA --> TOT[Weighted score / 100]
    DTW --> TOT
    P --> TOT
    TOT --> V[On-screen + spoken verdict]
    V --> C{Post it?}
    C -- yes, and filter passes --> G[Gallery + votes + weekly leaderboard]
    C -- no, or hang-up --> X[Audio deleted, stays private]
```

```mermaid
flowchart LR
    A[take.wav] --> F[audio_features]
    A --> STT[faster-whisper] --> SA[script_match]
    F --> M{reference clip?}
    M -- yes --> R[DTW pitch + energy, rate, pauses]
    M -- no --> P[delivery vs profile ranges]
    F --> ST[style judge]
    SA --> ST
    F --> CM[commitment]
    R & P & SA & ST & CM --> W[config/scoring.json weights]
```

Code map: `app/main.py` (pages and APIs), `app/static/app.js` + `swipe.js` (Generate and Challenge recording), `app/services.py`, `app/scoring.py`, `app/audio_features.py`, `app/bank.py` (optional celebrity pool), `app/challenges.py` (weekly JSON), `app/db.py`.

## Weekly challenge config

Each week is one JSON file in `challenges/`. The newest file whose `starts` date has passed is the live week. Each celebrity has a **locked phrase** of 1-2 sentences (3 max) that every caller reads, a style rubric (general delivery traits, no quotes), and a delivery profile. Every phrase is now one of 100 quotes by U.S. presidents (public-domain federal works, ranked 1-100 by how recognizable we estimate they are; see `docs/presidential-pool.md`). Week 1 features Kennedy's "Ask not", Theodore Roosevelt's "big stick" and Lincoln's Gettysburg Address. No nursery rhymes, proverbs, Shakespeare or movie lines.

Optional `reference_clip`: `path`, `source_url`, `license`, `attribution`, `transcript`, `start_s`, `end_s`. Only CC or public-domain licenses are accepted, and the trimmed duration must be 10-21 s. The clip is a hidden scoring reference only: the app never plays it or publishes it, WAVs in `references/` are git-ignored, and `/references/*` returns 404. Trim a local file you already have with:

```bash
./venv/bin/python scripts/ingest_reference.py --input ./local.wav --start 2 --end 18 --output references/name.wav
```

See `docs/LICENSED_CLIPS.md` for clip research on the week-1 names. Until a properly licensed clip is in place, the app uses the public-domain phrase and style-profile grading.

## Scoring (out of 100, configurable in `config/scoring.json`)

| Component | With reference clip | Without |
|---|---|---|
| Reference similarity (DTW pitch + energy, speaking rate, pause timing) | 40 | - |
| Delivery vs. style profile | - | 40 |
| Script accuracy (word-level match vs. locked phrase) | 20 | 20 |
| Style rubric (LLM, or free heuristic in mock mode) | 25 | 25 |
| Commitment | 15 | 15 |

### Tough grading and the completeness check
- **Difficulty curve:** every component value is raised to `difficulty.exponent` (1.25), and range scores are 1.0 only at the middle of a profile range (0.75 at its edge, steeper fall-off outside), so average takes score lower. Perfect ones still reach 100.
- **Completeness multiplier:** the whole line has to be read. `completeness` (in `app/scoring.py`) takes the *minimum* of syllable coverage (detected syllable nuclei vs the line's estimated syllables), duration coverage (speech span vs the shortest plausible read: profile `rate_sps` upper bound x 1.25) and voiced-time coverage, plus word recall when a transcript exists. Coverage of 0.90 or more costs nothing; at 0.55 or less the total is multiplied by 0; in between the factor is `((c - 0.55) / 0.35)^2`. A take that falls short shows "You didn't finish the line" and the factor appears in the score breakdown (`completeness x0.62`).
- **Honest limits:** without speech recognition this only measures *how much* was said, not *which words*. Someone babbling for the full length passes, a slow reader who covers about 80% of the line can still pass, and noisy syllable counting means borderline takes can be mis-scored either way. Where the browser has the Web Speech API (Chrome and friends), the site also sends the browser's recognized text as a *bonus signal that can only lower* the completeness factor (it never adds script points because the client could fake it). Server-side Whisper, when enabled, feeds the same word-recall check.

Off-script takes (fewer than half the phrase words) have delivery and reference credit scaled down. The leaderboard is `0.5 * AI + 0.5 * crowd`, with crowd stars shrunk toward the AI score until about 5 votes arrive. DTW constants were tuned only on synthetic voices and need recalibrating with real impressions.

## Safety rules built in

- **Parody positioning.** Celebrity names only: no photos, no real audio, no voice cloning. The host never imitates anyone. The disclaimer appears on every screen.
- **Consent.** Nothing is posted without an explicit "Post it". If you keep it private, the audio is deleted.
- **Content filter** on the transcript before posting, plus a report button (auto-hides after 3 reports) and `POST /admin/takedown/{id}` with `X-Admin-Token`.
- **Privacy.** Caller ids and IPs are stored only as salted HMAC hashes and never displayed. Gallery names are random ("Quick Gecko").
- **No transactions.** No payment code or dependencies (`tests/test_policy.py` enforces this).
- **Secrets.** `.env` is git-ignored. `.env.example` has placeholders only.

## Hosting (Render, free plan)

Live URL: **[https://two1-fun.onrender.com](https://two1-fun.onrender.com)**

A `render.yaml` Blueprint defines a single **free** web service named `21-fun`.
There is no paid disk, database, or instance type. Render injects `PORT`; the
process listens on `0.0.0.0`.

The free plan's filesystem is ephemeral: the SQLite database and uploaded takes
are stored under `data/` and disappear on each deploy or restart. That is fine
for a demo. Free instances also spin down after idle time, so the first request
after a nap can take a while.

Local models (Piper, Whisper) are not in the repo. Download them when you want
them with `./scripts/download_models.sh`. The Render demo runs without them
(`TAKE_STT=none`, browser speech synthesis for host lines).

## Tests

```bash
./venv/bin/python -m pytest
```

## License

MIT. See `LICENSE`. Piper voices used for local samples live in `../voice-identities/tts-models/` (see `SOURCE.txt` there). Generated sample WAVs are not committed.
