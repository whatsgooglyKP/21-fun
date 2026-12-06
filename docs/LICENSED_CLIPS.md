# Reference-clip research: week 1 (updated Dec 6, 2026; nothing downloaded or committed)

Rule: only Creative Commons (e.g. CC BY) or public-domain clips, 10-21 s, used only as a
hidden scoring reference. They are never played or published. Famous movie lines are not used.
Transcripts below are included only when a source page I actually opened stated them; otherwise
I note that no verified transcript was available.

| Celebrity | Candidate | License (as stated by the host) | Transcript / timestamps | Notes |
|---|---|---|---|---|
| Morgan Freeman | [Wikimedia Commons: BBC Radio 4 *The Film Programme*, 12 Sep 2008](https://commons.wikimedia.org/wiki/File:Morgan_freeman_bbc_radio4_film_programme_12_09_2008_b00dbcdn.flac), 31 s | **CC BY 3.0** (BBC; VRT ticket #2013111310011767) | **No verbatim transcript on the Commons file page.** The description says he discusses people's perception that he "embodies gravitas" — that phrase is in quotation marks in the description, not presented as a full line. The file is 31 s, so a 10-21 s trim (`start_s` / `end_s`) would be required. | Best *license* candidate. I did not listen to or download the file, so I cannot quote the spoken line. |
| Morgan Freeman | [Wikimedia Commons: CDC "The Picture of Health" PSA](https://commons.wikimedia.org/wiki/File:Morgan_Freeman-_The_Picture_of_Health_(-30).webm) (30 s) and the [20 s cut](https://commons.wikimedia.org/wiki/File:Morgan_Freeman-_The_Picture_of_Health_(-20).webm) | Listed on Commons as **Public domain** (Centers for Disease Control and Prevention) | **No verbatim transcript on the Commons file page.** The description paraphrases the PSA (looking and feeling fine, colorectal cancer screening) but does not quote it line for line. | Using a health PSA for a comedy game may look bad. Commons status is as stated by the uploader; Wikimedia gives no warranty. |
| Jack Nicholson | No CC or public-domain clip of his speaking voice found on Wikimedia Commons in this pass. Award-show and interview clips that turned up on YouTube (Oscars, BAFTA, BBC Archive *Film 82*) did **not** identify a Creative Commons license in the search results. | — | No verified CC transcript to list. | *The Little Shop of Horrors* (1960) is public domain on Commons, but it is a movie role and conflicts with the "no movie lines" rule. **Not recommended.** |
| Jason Statham | No Wikimedia Commons audio or video hits. Interview clips that turned up on YouTube did **not** identify a Creative Commons license in the search results. | — | No verified CC transcript to list. | Use the public-domain phrase fallback. |

YouTube's own "Creative Commons" search filter was not checked here (it needs a browser, and result snippets do not reliably show each video's license field).

**Recommendation:** ship week 1 with the public-domain phrases and style-profile grading for all three. Optionally add a trimmed BBC CC BY 3.0 Freeman clip later, once you approve it, confirm the spoken line yourself, and record `start_s` / `end_s` plus a verified transcript. A CC license on a recording does not grant the right to use a person's identity; that is one more reason for a legal check before anything public.

Use `scripts/ingest_reference.py` on a local file you already have. This project does not download celebrity audio.
