#!/bin/sh
# The orange-brown timbers along the walls of the nook: the grain of wood-tan-natural in the color of old varnished fir.
cd "$(dirname "$0")"; magick ../wood-tan-natural/color.jpg -strip -channel R -evaluate multiply 0.86 -channel G -evaluate multiply 0.66 -channel B -evaluate multiply 0.44 +channel -quality 90 color.jpg; cp ../wood-tan-natural/normal.jpg ../wood-tan-natural/roughness.jpg .
