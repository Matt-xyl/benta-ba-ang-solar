from pathlib import Path
from xml.etree import ElementTree as ET
import unittest

from solar.companion_plates import PLATES, original_svg
from solar.plate_checks import verify_plate


class PlateChecksTests(unittest.TestCase):
    def test_originals_and_standalone_editions(self):
        art=Path(__file__).resolve().parents[1]/'artifacts'
        for name in PLATES:
            with self.subTest(plate=name):
                verify_plate(name, (art/('figure-'+name+'.svg')).read_text(encoding='utf8'))
                verify_plate(name, original_svg(name).decode('utf8'))

    def test_text_without_data_marks_is_not_a_plate(self):
        art=Path(__file__).resolve().parents[1]/'artifacts'
        for name in PLATES:
            with self.subTest(plate=name):
                root=ET.fromstring((art/('figure-'+name+'.svg')).read_bytes())
                for parent in list(root.iter()):
                    for child in list(parent):
                        if child.tag.rsplit('}',1)[-1] in ('rect','path','line','circle','polygon','use'):
                            parent.remove(child)
                self.assertRaises(ValueError,verify_plate,name,ET.tostring(root,encoding='unicode'))

    def test_wrong_numeric_anchor_is_rejected(self):
        art=Path(__file__).resolve().parents[1]/'artifacts'
        svg=(art/'figure-02-tariff-cliff.svg').read_text(encoding='utf8')
        self.assertIn('3,089.36',svg)
        with self.assertRaises(ValueError):
            verify_plate('02-tariff-cliff',svg.replace('3,089.36','3,098.36'))
