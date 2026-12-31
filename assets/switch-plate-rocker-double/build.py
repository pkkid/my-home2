"""Double wall plate with two rockers. The parts are in assets/kit/plates.py. Wall at y=0."""
from bl.common import *
from plates import *


def build():
    switch(["rocker", "rocker"])
