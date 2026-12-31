"""Helpers for bedding, upholstery, and plush in the kids' rooms, after assets/kit/cushionkit.py.

The way of working: build a panel or cushion much finer than the browser could take, let Blender's cloth simulation settle it
(cloth a little larger than its filling, held short along the seams, so it puckers and creases by itself), then reduce it to a
budget and give the small mesh the surface directions of the fine one."""
import math
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform, delaunay_2d_cdt
from bl.common import add, join, material, material_spec
from cushionkit import (_inside, _retexture, block, collider, cushion, edge_distance, fill, normals, outline, pillow, points, reduce, relax, settle, shade,
    skin, weld, welt, wobble)
