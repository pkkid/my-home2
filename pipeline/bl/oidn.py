"""Denoises lightmaps with the Open Image Denoise that ships with Blender.

Blender leaves out the special lightmap filter, so this uses the general one in HDR mode.
"""
import ctypes as C, pathlib, sys
import bpy, numpy as np

_lib = None


def _load():
    global _lib
    if _lib is None:
        lib = pathlib.Path(bpy.app.binary_path).parent / "lib" / "libOpenImageDenoise.so.2"
        _lib = C.CDLL(str(lib))
        for f, r, a in (("oidnNewDevice", C.c_void_p, [C.c_int]), ("oidnCommitDevice", None, [C.c_void_p]),
                        ("oidnNewFilter", C.c_void_p, [C.c_void_p, C.c_char_p]),
                        ("oidnSetSharedFilterImage", None, [C.c_void_p, C.c_char_p, C.c_void_p, C.c_int] + [C.c_size_t] * 5),
                        ("oidnSetFilterBool", None, [C.c_void_p, C.c_char_p, C.c_bool]),
                        ("oidnCommitFilter", None, [C.c_void_p]), ("oidnExecuteFilter", None, [C.c_void_p]),
                        ("oidnReleaseFilter", None, [C.c_void_p]), ("oidnReleaseDevice", None, [C.c_void_p]),
                        ("oidnGetDeviceError", C.c_int, [C.c_void_p, C.POINTER(C.c_char_p)])):
            fn = getattr(_lib, f); fn.restype, fn.argtypes = r, a
    return _lib


def denoise(rgb, guides=()):
    """guides: clean position and normal maps, which keep unrelated islands apart."""
    lib = _load()
    h, w, _ = rgb.shape
    src = np.ascontiguousarray(rgb, np.float32); dst = np.zeros_like(src)
    dev = lib.oidnNewDevice(0); lib.oidnCommitDevice(dev)
    f = lib.oidnNewFilter(dev, b"RT")
    for name, arr in ((b"color", src), (b"output", dst)):
        lib.oidnSetSharedFilterImage(f, name, arr.ctypes.data, 3, w, h, 0, 0, 0)
    lib.oidnSetFilterBool(f, b"hdr", True)
    guides = [np.ascontiguousarray(g, np.float32) for g in guides]
    for name, arr in zip((b"albedo", b"normal"), guides):
        lib.oidnSetSharedFilterImage(f, name, arr.ctypes.data, 3, w, h, 0, 0, 0)
    if guides:
        lib.oidnSetFilterBool(f, b"cleanAux", True)
    lib.oidnCommitFilter(f); lib.oidnExecuteFilter(f)
    msg = C.c_char_p()
    if lib.oidnGetDeviceError(dev, C.byref(msg)):
        raise RuntimeError(f"denoise failed: {msg.value}")
    lib.oidnReleaseFilter(f); lib.oidnReleaseDevice(dev)
    return dst
