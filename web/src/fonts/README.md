# Fonts of the first screen and the fridge note

Three small copies that ship with the site, so nothing is loaded from anybody else. `make.py` makes them (`uv run --with fonttools --with brotli web/src/fonts/make.py`). They hold only plain Latin letters, digits, and signs, and the handwriting also has letters with accents, for names in the log book: a new sign on the first screen or the note needs a line there. Checked in December 2026.

| File | What | Source |
|---|---|---|
| `title.woff2` | Title, line below it, and the big button | Marcellus by Brian J. Bonislawsky, DBA Astigmatic. https://github.com/google/fonts/tree/main/ofl/marcellus |
| `text.woff2` | Everything else on that screen, and the bar in the corner, weights 500 to 600 | Sofia Sans Condensed by The Sofia Sans Project Authors. https://github.com/lettersoup/Sofia-Sans |
| `hand.woff2` | The note on the fridge, the sheet with all chores, and the log book. Loaded when the note is first shown | Patrick Hand by Patrick Wagesreiter. https://github.com/google/fonts/tree/main/ofl/patrickhand |

**Licenses.** All are under the SIL Open Font License 1.1, which allows changing and shipping them. The full texts are in `title-license.txt`, `text-license.txt`, and `hand-license.txt`, and each font file names its license inside. The license keeps the name "Marcellus" for the unchanged original, so the copies here are called "Suburbia Title" and "Suburbia Text". "Suburbia Hand" got a name of its own the same way.

The paper under this handwriting is in `web/src/paper/`: `make.py` there makes both pictures, and `book.py` the pages and the cover of the log book, all by code.
