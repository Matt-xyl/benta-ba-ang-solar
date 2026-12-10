"""Check the displayed chart against exact April settlement, including open endpoints."""
from fractions import Fraction as F
import unittest
from xml.etree import ElementTree as ET

from solar.april_claim import april
from solar.companion import april_figure
from solar.ledger import cents


class CompanionGapTests(unittest.TestCase):
    def test_plotted_gap_and_endpoint_conventions(self):
        m = april()
        baseline = m.curve.bill(m.total)
        # Enumerate the endpoints of every cash segment around the quotation,
        # independent of the generator's choice of the 50 kWh tariff edge.
        ends = {baseline - m.fixed - max(0, net)
                for segment in m.components() for net in (segment.va, segment.vb)}
        left = max(v for v in ends if v < 3000)
        right = min(v for v in ends if v > 3000)
        self.assertEqual((cents(left), cents(right)), ("2859.68", "3089.36"))
        self.assertIsNone(m.quote(left))
        self.assertIsNone(m.quote(3000))
        self.assertIsNotNone(m.quote(right))
        self.assertIsNotNone(m.quote(F(2750)))
        self.assertIsNotNone(m.quote(F(3200)))
        root = ET.fromstring(april_figure())
        svg = root.find('svg')
        self.assertEqual(svg.attrib['aria-labelledby'], 'gap-title gap-desc')
        circles = svg.findall('circle')
        self.assertNotEqual(circles[0].attrib['fill'], circles[1].attrib['fill'])
        for circle, value in zip(circles, (left, right), strict=True):
            self.assertAlmostEqual(float(circle.attrib['cx']), float(18 + (value-2750)*444/450), places=3)
        self.assertIn('nearest centavo', root.findtext('figcaption'))
