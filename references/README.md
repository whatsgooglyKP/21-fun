# Reference clips (hidden scoring references only)

Rules (enforced by `app/challenges.py` and by the web app, which never serves this folder):

- Only Creative Commons (e.g. CC BY) or public-domain (e.g. US federal government work) clips, 10-21 seconds.
- Record `source_url`, `license`, `license_url`, `attribution`, `transcript`, `start_s`, and `end_s` in the weekly challenge JSON.
- Never played in the app, never published on the site, never committed to git (`*.wav` is git-ignored here).
- The site shows the attribution text only.
- No standard-license video downloads. No famous movie lines.

Use `scripts/ingest_reference.py` to trim and normalize a local file that you already have. Do not commit the output WAV.

`stand-in-*.wav` files are locally generated TTS stand-ins used for tests. They are NOT celebrity audio.
