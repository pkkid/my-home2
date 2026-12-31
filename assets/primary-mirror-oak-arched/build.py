"""Mirror that stands on the oak dresser: thick posts, a flat arch, a stepped crown."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


W, H, S = .58, 1.24, .088                                     # half width, height, width of the posts


def arch(n=28): return [(-(W - S) + 2 * (W - S) * i / n, .955 + .095 * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]


def build():
    A = arch(); P = []
    for s in (-1, 1): P.append(board("post", (s * W, -.028, 0), (s * (W - S), .030, .985), OAK, "z", .004, 3 + s)); P.append(board("bead", (s * (W - S + .010), -.034, .07), (s * (W - S - .002), -.020, .958), OAK, "z", .003, 6 + s))
    P.append(board("sill", (-W + S - .001, -.028, 0), (W - S + .001, .030, .075), OAK, "x", .003, 8)); crown = [(-W, .984), (-(W - S), .984)] + A + [(W - S, .984), (W, .984), (W, 1.145), (-W, 1.145)]
    crown = [(-W, .984), (-W + S, .984)] + A[1:-1] + [(W - S, .984), (W, .984), (W, 1.145), (-W, 1.145)]; P.append(grain(extrude("crown", crown, .056, OAK, at=-.027, bevel=.0025), "x", 9))
    P.append(bar("arch-bead", [(x, -.030, z + .006) for x, z in A], .014, .012, OAK, across=(0, 0, 1), r=.004)); P += [board("strip", (-W + .004, -.0345, z), (W - .004, -.024, z + .012), OAK, "x", .003, 20 + i) for i, z in enumerate((1.070, 1.128))]
    P.append(board("cap", (-W - 0.0, -.040, 1.143), (W, .035, 1.185), OAK, "x", .010, 11)); P.append(board("cap2", (-W + .012, -.034, 1.184), (W - .012, .033, H), OAK, "x", .016, 12)); P.append(board("back", (-W + .02, .022, .02), (W - .02, .0295, 1.13), "wood-pine-walnut", "z", 0, 13)); fuse("frame", P)
    g = [(-(W - S) - .004, .070), (W - S + .004, .070)] + [(x, z + .002) for x, z in A[::-1]]; me = bpy.data.meshes.new("mirror"); n = len(A); bm = bmesh.new(); up = [bm.verts.new((x, .004, z + .002)) for x, z in A]; dn = [bm.verts.new((x, .004, .070)) for x, z in A]
    for i in range(n - 1): bm.faces.new((dn[i], dn[i + 1], up[i + 1], up[i]))
    bm.normal_update()
    if bm.faces[:][0].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); add("mirror", me, "mirror-silver", role="mirror")
