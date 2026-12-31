"""Six-drawer dresser of light acacia planks with black bar pulls. Where the two columns of drawers meet, the plank ends run in a crooked line."""
from cases import *


def build(): light_dresser(1.58, 0.398, 0.934); bpy.data.objects["case"].data.transform(Matrix.Translation((0, 0.011, 0)))

