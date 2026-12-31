"""Double wall plate, toggle and rocker. The parts are in assets/kit/plates.py. Wall at y=0."""
from bl.common import *
from plates import *


def build():
    switch(["toggle", "rocker"])
