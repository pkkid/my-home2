"""White terry bath mat with a woven border."""
from bl.common import *
from matkit import mat


def build(): mat(.74, .50, "towel-terry-white", .045, seed=9, high=.014, groove=.0022, corner=.012); world_uv(bpy.data.objects["mat"])
