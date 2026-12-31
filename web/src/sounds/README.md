# Recordings

Most sounds are made from numbers in `engine/noises.ts`: water, ice, pouring, gas, the crackle of the fires, the sizzle of the grill, bites, engines, the car on the street, the doorbell, and the breeze. A helper (`engine/sound.worker.ts`) makes them beside the picture. These are recordings, all CC0 (https://creativecommons.org/publicdomain/zero/1.0/). The license was checked on the page of each one in December 2026.

`steps.mp3` and `around.mp3` hold many short clips one after another, and `clips.json` says where each one lies. `make.py` fetches the recordings, checks that their pages still say CC0, and cuts these two again (`uv run web/src/sounds/make.py`). Nothing is loaded before the visitor walks.

| File | What | Source |
|---|---|---|
| `flush.mp3` | Lever, rush, gurgle | "Flushing Toilet" by SoundDesignForYou, https://freesound.org/s/646700/ |
| | The tank fills up and the valve closes | "Toilet Flushing.wav" by MaGs_007, https://freesound.org/s/349360/ |
| `steps.mp3` | Wood | doctorphil, https://freesound.org/s/536770/ |
| | Tile | SpliceSound, https://freesound.org/s/170506/ |
| | Concrete | https://freesound.org/s/565843/ |
| | Rugs and carpet | MindlessTrails, https://freesound.org/s/509534/ |
| | Wood stairs | Anthousai, https://freesound.org/s/398784/ |
| | Grass and gravel | jedg, https://freesound.org/s/505833/ and https://freesound.org/s/505831/ |
| | Pavers | xkeril, https://freesound.org/s/677069/ |
| | Asphalt | soundmary, https://freesound.org/s/117627/ |
| | Deck boards | PMarcy, https://freesound.org/s/399309/ |
| | Shed floor and ramp | florianreichelt, https://freesound.org/s/459970/ |
| | Roof shingles | Made from the asphalt and deck steps |
| `around.mp3` | Robin, white-throated sparrow, crickets far away | TRP, https://freesound.org/s/616969/, https://freesound.org/s/616963/, https://freesound.org/s/616609/ |
| | Cardinal | TheKingOfGeeks360, https://freesound.org/s/799265/ |
| | Song sparrow | kvgarlic, https://freesound.org/s/171463/ |
| | Chickadee | nfrae, https://freesound.org/s/703254/ |
| | Blue jay | cognito perceptu, https://freesound.org/s/57906/ |
| | Mourning dove | https://freesound.org/s/456930/ |
| | Single cricket | mycompasstv, https://freesound.org/s/480902/ |
| | A door opens | RutgerMuller, https://freesound.org/s/104020/ and lreeve, https://freesound.org/s/874892/ |
| | A door catches | lreeve (the same) and swiftoid, https://freesound.org/s/184307/ |
| | Chair on a wood floor | harrietniamh, https://freesound.org/s/219677/ |
| | Closet panels and office chairs roll | gamedog74, https://freesound.org/s/432633/ and SoundsForHim, https://freesound.org/s/413027/ |
| | Sliding glass door | goblinjack, https://freesound.org/s/376407/ |
| | Curtain and shower curtain rings | ryancacophony, https://freesound.org/s/202013/, amholma, https://freesound.org/s/344363/, and metrostock99, https://freesound.org/s/345102/ |
| | Curtains without rings | 478oUUGLdhedgLJ, https://freesound.org/s/718599/ and Warrick_Lendon, https://freesound.org/s/542629/ |
| | Cloth shades | Meklips, https://freesound.org/s/614224/ and WavJunction.com, https://freesound.org/s/553526/ |
| | Slatted blind, up and down | timgormly, https://freesound.org/s/145385/ and https://freesound.org/s/145386/ |
| | Fridges and freezer | babuhr, https://freesound.org/s/513340/ and dr19, https://freesound.org/s/427089/ |
| | Oven, dishwasher, washer, dryer, and grill | cMilan, https://freesound.org/s/426771/, ryanharding95, https://freesound.org/s/272429/, and bolkmar, https://freesound.org/s/503477/ |
| | Shower door | kyles, https://freesound.org/s/455830/ |
| | Toilet lid | ryanharding95, https://freesound.org/s/272443/ and jimbo555, https://freesound.org/s/630491/ |
| | Patio umbrella | filipiwo, https://freesound.org/s/463843/, Kinoton, https://freesound.org/s/351411/, and ekfink, https://freesound.org/s/235491/ |
| | Soap pump | 16F_Panska_Belakova_Marketa, https://freesound.org/s/499324/ |
| | Soap on the hands | justeluis, https://freesound.org/s/185057/ |
| | Aquarium filter | kyles, https://freesound.org/s/635477/ |
| | Refrigerator | p0lter, https://freesound.org/s/413566/ |

`flush.mp3` was cut from both to 8.2 seconds, in time with the water in `engine/water.ts`: rush from 1.4, empty with a gurgle at 4.3, full again at 7.8.
