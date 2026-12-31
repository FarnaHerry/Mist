# SPDX-License-Identifier: MIT
import configparser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from theme import build, FAMILIES


class Themes(unittest.TestCase):
    def test_pairs(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            build(root)
            self.assertEqual(len(list(root.glob("*/*"))), 16)
            for family, opacity in FAMILIES.items():
                for dark, alpha in enumerate(opacity):
                    path = root / family / (family + ("Dark" if dark else ""))
                    config = configparser.ConfigParser(interpolation=None)
                    config.read(path.with_suffix(".kvconfig"))
                    for option in ("translucent_windows", "blurring", "popup_blurring"):
                        self.assertTrue(config.getboolean("%General", option))
                    elements = {e.get("id"): e for e in ET.parse(path.with_suffix(".svg")).iter()
                                if e.get("id")}
                    self.assertEqual(float(elements["glass-normal"].get("fill-opacity")), alpha)
                    for section in config.sections():
                        for key in ("frame.element", "interior.element"):
                            if key not in config[section]:
                                continue
                            name = config[section][key]
                            suffix = "" if section == "Focus" else "-normal"
                            self.assertIn(name + suffix, elements)
                            if key == "frame.element":
                                for side in ("left", "top", "right", "bottom",
                                             "topleft", "topright", "bottomleft", "bottomright"):
                                    self.assertIn(f"{name}{suffix}-{side}", elements)
                    for mark in ("checkbox-checked", "radio-checked", "checkbox-tristate"):
                        self.assertIn(mark + "-normal", elements)


if __name__ == "__main__":
    unittest.main()
