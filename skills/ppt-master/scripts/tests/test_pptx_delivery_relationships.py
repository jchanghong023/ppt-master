#!/usr/bin/env python3
"""Regress delivery audits for custom shows and part-local relationships.

Usage: python3 -m unittest tests.test_pptx_delivery_relationships
Examples: Run the command from the scripts directory.
Dependencies: python-pptx and the local delivery checker.
"""

from __future__ import annotations

import posixpath
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

from pptx_delivery_check import audit_pptx_delivery


NS = {
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
    's': 'http://www.w3.org/2000/svg',
    'c': 'http://schemas.openxmlformats.org/drawingml/2006/chart',
}
REL_BASE = NS['r'] + '/'


def _xml(root: ET.Element) -> bytes:
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def _rewrite_package(path: Path, mutate) -> None:
    with zipfile.ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist()}
    mutate(entries)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)


def _add_relationship(entries: dict, part: str, rid: str, kind: str, target: str) -> None:
    rels = posixpath.join(posixpath.dirname(part), '_rels', posixpath.basename(part) + '.rels')
    root = ET.fromstring(entries[rels])
    ET.SubElement(root, '{%s}Relationship' % NS['rel'], {
        'Id': rid, 'Type': REL_BASE + kind, 'Target': target,
    })
    entries[rels] = _xml(root)


def _source(path: Path, *, chart: bool = False, mutate=None) -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(10), Inches(5.625)
    for _ in range(3):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1), Inches(1), Inches(4), Inches(1))
        shape.text = 'Bonjour'
        shape.text_frame.paragraphs[0].runs[0].font.size = Pt(18)
    if chart:
        data = CategoryChartData()
        data.categories = ['Old A', 'Old B']
        data.add_series('Original', [8, 2])
        prs.slides[0].shapes.add_chart(
            XL_CHART_TYPE.AREA, Inches(1), Inches(2.5), Inches(4), Inches(2), data,
        )
    prs.save(path)
    if mutate:
        _rewrite_package(path, mutate)


def _show_fixture(entries: dict, *, action: bool = False) -> None:
    root = ET.fromstring(entries['ppt/presentation.xml'])
    shows = ET.SubElement(root, '{%s}custShowLst' % NS['p'])
    show = ET.SubElement(shows, '{%s}custShow' % NS['p'], {'name': 'Demo', 'id': '42'})
    slides = ET.SubElement(show, '{%s}sldLst' % NS['p'])
    ET.SubElement(slides, '{%s}sld' % NS['p'], {
        '{%s}id' % NS['r']: root.find('p:sldIdLst/p:sldId', NS).get('{%s}id' % NS['r']),
    })
    entries['ppt/presentation.xml'] = _xml(root)
    props = ET.fromstring(entries['ppt/presProps.xml'])
    show_pr = ET.SubElement(props, '{%s}showPr' % NS['p'])
    ET.SubElement(show_pr, '{%s}custShow' % NS['p'], {'id': '42'})
    entries['ppt/presProps.xml'] = _xml(props)
    if action:
        root = ET.fromstring(entries['ppt/slides/slide1.xml'])
        ET.SubElement(root.find('.//p:sp/p:nvSpPr/p:cNvPr', NS), '{%s}hlinkClick' % NS['a'], {
            'action': 'ppaction://customshow?id=42&return=true',
        })
        entries['ppt/slides/slide1.xml'] = _xml(root)


def _diagram_fixture(entries: dict) -> None:
    root = ET.fromstring(entries['ppt/slides/slide1.xml'])
    frame = ET.fromstring(
        f'<p:graphicFrame xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}" '
        'xmlns:dgm="http://schemas.openxmlformats.org/drawingml/2006/diagram">'
        '<p:nvGraphicFramePr><p:cNvPr id="90" name="Diagram"/><p:cNvGraphicFramePr/>'
        '<p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="6000000" y="1000000"/>'
        '<a:ext cx="2000000" cy="1000000"/></p:xfrm><a:graphic>'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/diagram">'
        '<dgm:relIds r:dm="rIdDiagram"/></a:graphicData></a:graphic></p:graphicFrame>'
    )
    root.find('p:cSld/p:spTree', NS).append(frame)
    entries['ppt/slides/slide1.xml'] = _xml(root)
    entries['ppt/diagrams/data1.xml'] = (
        '<dgm:dataModel xmlns:dgm="http://schemas.openxmlformats.org/drawingml/2006/diagram" '
        'xmlns:dsp="http://schemas.microsoft.com/office/drawing/2008/diagram">'
        '<dgm:extLst><dsp:dataModelExt relId="rIdDrawing"/></dgm:extLst></dgm:dataModel>'
    ).encode()
    entries['ppt/diagrams/drawing1.xml'] = b'<drawing xmlns="urn:test">Native drawing</drawing>'
    _add_relationship(entries, 'ppt/slides/slide1.xml', 'rIdDiagram', 'diagramData', '../diagrams/data1.xml')
    _add_relationship(entries, 'ppt/slides/slide1.xml', 'rIdDrawing', 'diagramDrawing', '../diagrams/drawing1.xml')


class PptxDeliveryRelationshipTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'source.pptx'

    def test_delivery_checks_custom_show_semantic_closure(self) -> None:
        _source(self.source, mutate=lambda entries: _show_fixture(entries, action=True))
        valid = audit_pptx_delivery(self.source)
        self.assertFalse(any(item['code'] == 'dangling_custom_show_reference' for item in valid['errors']))

        def remove_show(entries):
            root = ET.fromstring(entries['ppt/presentation.xml'])
            root.remove(root.find('p:custShowLst', NS))
            entries['ppt/presentation.xml'] = _xml(root)
        _rewrite_package(self.source, remove_show)
        broken = audit_pptx_delivery(self.source)
        issues = [item for item in broken['errors'] if item['code'] == 'dangling_custom_show_reference']
        self.assertEqual(len(issues), 2, broken)
        self.assertTrue(all('42' in item['message'] for item in issues))

    def test_delivery_reports_xml_unused_relationships(self) -> None:
        _source(self.source, chart=True)
        valid = audit_pptx_delivery(self.source)
        self.assertFalse(any(item['code'] == 'unreferenced_slide_relationship' for item in valid['errors']))
        _rewrite_package(self.source, lambda entries: _add_relationship(
            entries, 'ppt/slides/slide1.xml', 'rIdUnused', 'chart', '../charts/chart1.xml',
        ))
        report = audit_pptx_delivery(self.source)
        issues = [item for item in report['advisories'] if item['code'] == 'unreferenced_slide_relationship']
        self.assertEqual(len(issues), 1, report)
        self.assertIn('rIdUnused', issues[0]['message'])

    def test_diagram_drawing_relationship_ids_are_part_local(self) -> None:
        def modern_diagram(entries):
            _diagram_fixture(entries)
            entries['ppt/diagrams/_rels/data1.xml.rels'] = _xml(ET.Element('{%s}Relationships' % NS['rel']))
            entries['ppt/diagrams/modern.xml'] = entries['ppt/diagrams/drawing1.xml']
            _add_relationship(entries, 'ppt/diagrams/data1.xml', 'rIdDrawing', 'diagramDrawing', 'modern.xml')
        _source(self.source, mutate=modern_diagram)
        report = audit_pptx_delivery(self.source)
        unused = [item for item in report['advisories'] if item['code'] == 'unreferenced_slide_relationship']
        self.assertEqual(len(unused), 1, report)
        self.assertIn('rIdDrawing', unused[0]['message'])
