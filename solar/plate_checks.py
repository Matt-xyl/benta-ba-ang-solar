"""Check subject matter as well as drawable geometry in the two published SVG editions."""
from calendar import month_abbr
from collections import Counter
from xml.etree import ElementTree as ET
import re


def verify_plate(name, svg):
    root = ET.fromstring(svg)
    ns = '{http://www.w3.org/2000/svg}'
    if root.tag != ns+'svg':
        raise ValueError('not an SVG plate')
    counts = Counter(el.tag.removeprefix(ns) for el in root.iter())
    if any(counts[k] for k in ('image', 'linearGradient', 'radialGradient', 'script', 'foreignObject')):
        raise ValueError('plate includes unsupported raster, shading or embedded content')
    # Matplotlib keeps labels as XML comments next to the outlined glyphs;
    # the hand-drawn public plates instead carry ordinary SVG text elements.
    text = ' '.join(''.join(root.itertext()).split()) + ' ' + ' '.join(re.findall(r'<!--\s*(.*?)\s*-->', svg, re.S))
    monthly = [month_abbr[i] for i in range(1, 13)]
    labels = {
        '01-savings-envelope': monthly + ['2,541.72', '4,772.58'],
        '02-tariff-cliff': ['2,859.68', '3,089.36', '3,000', '400 kWh', 'attained'],
        '03-credit-bank': monthly + ['650 kWh', 'Cash paid', 'credit'],
    }
    if name not in labels or not all(s in text for s in labels[name]):
        raise ValueError('missing plate-specific comparison labels: '+name)
    native = {
        '01-savings-envelope': counts['circle'] >= 24 and counts['polygon'] >= 12 and counts['line'] >= 12,
        '02-tariff-cliff': counts['circle'] >= 2 and counts['line'] >= 6 and counts['path'] >= 2,
        '03-credit-bank': counts['rect'] >= 13 and counts['line'] >= 6,
    }
    is_mpl = (counts['path'] >= 25 and counts['use'] >= 20
              and any(e.attrib.get('id')=='axes_1' for e in root.iter()))
    if not (native[name] or is_mpl):
        raise ValueError('missing chart geometry: '+name)
