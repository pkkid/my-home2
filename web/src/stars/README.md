# The sky in the telescope

Loaded only when somebody looks through the telescope in the living room at night. `make.py` makes the files here (`uv run --with numpy --with pillow web/src/stars/make.py`), `heaven.ts` draws the sky, and `web/lab/stars.html` shows it without the house. Checked in December 2026.

| File | What | Source |
|---|---|---|
| `stars.bin` | 39,471 real stars: direction, brightness, and color | SKY2000 Master Catalog, Version 5. J. R. Myers, C. B. Sande, A. C. Miller, W. H. Warren Jr., D. A. Tracewell. NASA Goddard Space Flight Center, Flight Dynamics Division, 2006. https://vizier.cfa.harvard.edu/ftp/cats/V/145/ |
| `moon.webp` | The near side of the moon | CGI Moon Kit, NASA's Scientific Visualization Studio, visualization by Ernie Wright, from pictures of the Lunar Reconnaissance Orbiter. https://svs.gsfc.nasa.gov/4720 |
| `names.json` | What is in the middle of the picture, and the lines of the constellations (`make.py lines`) | Written for this project |
| `finds.ts` | The things to find beside the view | Written for this project |

**Licenses.** Both sources are works of NASA, an agency of the US government, whose material is generally free of copyright in the US. The star catalog comes without a license text of its own, so this follows from who made it. NASA asks to be named as the source, and this table does that. Not used on purpose: the Hipparcos catalog (not for commercial use) and the Yale Bright Star Catalogue (its terms for changed copies are unclear).

**Not from a catalog.** Jupiter, Saturn, and their moons are drawn by code, at made-up places on the path of the planets. The planets and the Ring Nebula are 1.6 times their real size, so that they are worth finding. The faintest stars and the stars of the Hercules Cluster are made by code, always the same ones.

**The view.** A clear night in the middle of May, about 10 pm, from a rounded 40 degrees north. That is a generic place, not the place of the house. The moon stands where the moon of our night sky does.
