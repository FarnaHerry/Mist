#!/usr/bin/env python3
"""Read back a built MistIce theme with the native Xcursor library."""
from ctypes import CDLL, POINTER, Structure, c_int, c_uint, c_char_p, c_void_p
from pathlib import Path
import json
import os
import sys
from xml.etree import ElementTree

from build import SIZES, designs, ALIASES


class Image(Structure):
    _fields_ = [(key, c_uint) for key in "version size width height xhot yhot delay".split()] + [
        ("pixels", POINTER(c_uint))]


class Images(Structure):
    _fields_ = [("count", c_int), ("images", POINTER(POINTER(Image))), ("name", c_char_p)]


lib = CDLL("libXcursor.so.1")
lib.XcursorFilenameLoadAllImages.argtypes = [c_char_p]
lib.XcursorFilenameLoadAllImages.restype = POINTER(Images)
lib.XcursorImagesDestroy.argtypes = [c_void_p]
lib.XcursorImagesDestroy.restype = None


def verify(root):
    for name, (hot, frames) in designs().items():
        directory = root / "cursors_scalable" / name
        meta = json.loads((directory / "metadata.json").read_text())
        assert len(meta) == len(frames)
        for item in meta:
            ElementTree.parse(directory / item["filename"])
            assert item["nominal_size"] == 40 and (item["hotspot_x"], item["hotspot_y"]) == hot
        ptr = lib.XcursorFilenameLoadAllImages(os.fsencode(root / "cursors" / name))
        assert ptr, name
        try:
            assert ptr.contents.count == len(SIZES)*len(frames), name
            for i in range(ptr.contents.count):
                img = ptr.contents.images[i].contents
                size = SIZES[i // len(frames)]
                assert img.width == img.height == img.size == size
                assert (img.xhot, img.yhot) == tuple((v*size+20)//40 for v in hot)
                assert img.delay == meta[i % len(frames)].get("delay", 0)
                assert any(img.pixels[i] for i in range(size*size)), name
                if name in ("default", "pointer", "progress", "right_ptr"):
                    assert img.pixels[img.yhot*size + img.xhot] >> 24, (name, size)
        finally:
            lib.XcursorImagesDestroy(ptr)
    for key, names in ALIASES.items():
        for folder in (root / "cursors", root / "cursors_scalable"):
            for name in names.split():
                assert (folder / name).samefile(folder / key), name
    print(f"OK: {root}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
