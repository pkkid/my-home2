# The music of the piano

Everything in `web/src/piano/` is made from this folder: the pages of the book, the notes with their fingers, the recorded sound, and the hand.

| Song | Notes from | License |
|---|---|---|
| Gymnopédie No. 1, Erik Satie (1888) | Mutopia Project, piece 37, typeset by Evin Robertson | Public domain, stated in the file |
| Clair de lune, Claude Debussy (1905) | Mutopia Project, piece 1778, typeset by Keith OHara. Shortened: bars 1 to 26, then 51 to the end | Public domain, stated in the file |
| Nocturne op. 9 no. 2, Frédéric Chopin (1832) | Set by hand for this project after a 1905 print by Aug. Cranz (archive.org, `nocturneop9no200chop`). Bars 1 to 16, with a last bar of our own | The print is in the public domain |
| Porch Light | Written for this project | Ours |
| Moth at the Window | Written for this project. Asked for by the owner as a quiet, sad piece in the mood of a game they like. No tune or passage from it was used | Ours |
| Wasps in the Eaves | Written for this project. A fast duel in three-four time, asked for the same way. No tune or passage from the game was used | Ours |

The Chopin files on Mutopia are CC BY-SA, so they were not used.

**Sound:** FreePats "Upright Piano KW" of 2022-02-21, CC0 1.0 (`cc0.txt` in the archive),
<https://freepats.zenvoid.org/Piano/UprightPianoKW/UprightPianoKW-SFZ+FLAC-20220221.7z>. Unpack it into `build/piano/upright`.
The real piano is out of tune in the bass, and its two microphones partly cancel each other. `make.py sound` tunes every key, uses one microphone, and makes 128 kbit/s files.
No song may get louder than the speakers can play (peak 1.0 in `piano-test.mjs`). Fast, full chords add up, so check that after changing `loud`.

**Hand:** `assets/hand-open/export_piano.py` writes it to `build/piano/hand.npz`.

## Making it again

```sh
.tools/blender/blender -b --factory-startup -P assets/hand-open/export_piano.py
uv run --no-project --with lilypond --with mido --with numpy --with pillow media/piano/make.py [pages] [notes] [sound] [hand]
cd web && node tools/piano-hands.mjs worst
```

- `songs/*.ly` holds the notes. The printed page and the music come from the same file, one MIDI track per hand.
- `make.py` chooses the fingers, the pedal, and how loud and how steady each note is.
- `piano-hands.mjs` says how far the fingertips are from their keys, for every note, and which are the worst. Run it after any change to notes or fingers.
- A few chords are wider than a hand. Their inner notes sound, but no finger plays them.
