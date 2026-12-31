"""Slate plush throw over the back of the wall sofa. The shape is in assets/rec-room-kit/reckit.py."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("reckit", ROOT / "assets/rec-room-kit/reckit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def build(): kit.throw('wall', -.1, 1.25, 'fabric-plush-slate', (64, -80), 5)
