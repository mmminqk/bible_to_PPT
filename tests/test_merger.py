"""
tests/test_merger.py

pptx_merger / slide_utils 단위 테스트:
- 다른 PPT의 그림·배경 그림·하이퍼링크가 관계 ID까지 올바르게 복사되는지
- 옮길 수 없는 개체(차트)는 빼고 경고를 남기는지
- 지운 {{태그}} 슬라이드가 파일 안에 남지 않는지
- 같은 파일 안에서 슬라이드를 복제할 때 그림이 유지되는지
"""

import io
import os
import sys
import tempfile
import unittest
import zipfile

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches
from lxml import etree

from pptx_generator.pptx_merger import merge_worship_ppt
from pptx_generator.slide_utils import copy_slide, delete_slide

R_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
SUNDAY = os.path.join(ROOT_DIR, 'pptx_template', 'sunday_template.pptx')

def _png():
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), (200, 30, 30)).save(buf, 'PNG')
    buf.seek(0)
    return buf


def _make_song_pptx(path, with_chart=False):
    prs = Presentation()
    for i in range(2):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.shapes.add_picture(_png(), Inches(1), Inches(1), Inches(1), Inches(1))
        box = slide.shapes.add_textbox(Inches(1), Inches(3), Inches(4), Inches(1))
        run = box.text_frame.paragraphs[0].add_run()
        run.text = f'가사 {i + 1}'
        run.hyperlink.address = 'https://example.com/'
        # 배경 그림: 그림 관계를 하나 더 만들어 bg에 연결
        _, r_id = slide.part.get_or_add_image_part(_png())
        bg_xml = (
            '<p:bg xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            f'xmlns:r="{R_NS}"><p:bgPr><a:blipFill><a:blip r:embed="{r_id}"/>'
            '<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'
        )
        slide._element.cSld.insert(0, etree.fromstring(bg_xml))
    if with_chart:
        data = CategoryChartData()
        data.categories = ['a', 'b']
        data.add_series('s', (1, 2))
        prs.slides[0].shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, 0, 0, Inches(3), Inches(2), data)
    prs.save(path)


def _assert_all_relationships_resolve(test, prs):
    """모든 슬라이드의 r:* 참조가 그 슬라이드의 관계에 실제로 있어야 한다."""
    for idx, slide in enumerate(prs.slides):
        rel_ids = set(slide.part.rels.keys())
        for node in slide._element.iter(etree.Element):
            for attr, value in node.attrib.items():
                if attr.startswith('{%s}' % R_NS) and value:
                    test.assertIn(value, rel_ids, f'{idx}번 슬라이드의 {attr}={value} 관계가 없습니다')


@unittest.skipUnless(os.path.isfile(SUNDAY), 'sunday_template.pptx가 없습니다')
class TestMerger(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _path(self, name):
        return os.path.join(self.tmp.name, name)

    def test_merge_copies_images_backgrounds_and_links(self):
        song = self._path('song.pptx')
        _make_song_pptx(song)
        out = self._path('out.pptx')
        warnings = []

        template_count = len(Presentation(SUNDAY).slides)
        merge_worship_ppt(SUNDAY, None, {'시작찬양': song}, out, warnings=warnings)

        prs = Presentation(out)
        # 태그 슬라이드 5장이 빠지고, 시작찬양 자리에 2장이 들어가며, 말씀 슬롯은 비어 있으므로 빠진다
        self.assertEqual(len(prs.slides), template_count - 5 + 2)
        self.assertEqual(warnings, [])
        _assert_all_relationships_resolve(self, prs)

        song_slides = [s for s in prs.slides
                       if any(sh.has_text_frame and sh.text_frame.text.startswith('가사') for sh in s.shapes)]
        self.assertEqual(len(song_slides), 2)
        for slide in song_slides:
            pic = next(sh for sh in slide.shapes if sh.shape_type == 13)
            self.assertTrue(pic.image.blob.startswith(b'\x89PNG'))
            self.assertTrue(slide._element.xpath('./p:cSld/p:bg//a:blip'))
            links = [r for r in slide.part.rels.values() if r.is_external]
            self.assertTrue(any(r.target_ref == 'https://example.com/' for r in links))

        with zipfile.ZipFile(out) as z:
            names = z.namelist()
        # 같은 경로가 두 번 저장되면 안 된다 (PowerPoint '복구' 원인)
        self.assertEqual(len(names), len(set(names)))
        # 같은 그림(노래 2장 x 그림·배경)은 한 번만 들어간다
        song_media = {r.target_part.partname for s in song_slides for r in s.part.rels.values()
                      if not r.is_external and r.reltype.endswith('/image')}
        self.assertEqual(len(song_media), 1)

    def test_chart_is_skipped_with_warning(self):
        song = self._path('song_chart.pptx')
        _make_song_pptx(song, with_chart=True)
        out = self._path('out_chart.pptx')
        warnings = []
        merge_worship_ppt(SUNDAY, None, {'시작찬양': song}, out, warnings=warnings)
        self.assertEqual(len(warnings), 1)
        self.assertIn('차트', warnings[0])
        _assert_all_relationships_resolve(self, Presentation(out))

    def test_missing_slot_file_is_a_warning_not_stdout(self):
        out = self._path('out_missing.pptx')
        warnings = []
        merge_worship_ppt(SUNDAY, None, {'시작찬양': self._path('없는파일.pptx')}, out, warnings=warnings)
        self.assertEqual(len(warnings), 1)
        self.assertIn('찾을 수 없어', warnings[0])

    def test_deleted_slides_are_removed_from_package(self):
        out = self._path('out_deleted.pptx')
        merge_worship_ppt(SUNDAY, None, {}, out)
        prs = Presentation(out)
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
        slide_parts = [n for n in names if n.startswith('ppt/slides/slide') and n.endswith('.xml')]
        self.assertEqual(len(slide_parts), len(prs.slides))
        self.assertEqual(len(names), len(set(names)))

    def test_copy_within_same_presentation_keeps_images(self):
        song = self._path('song_same.pptx')
        _make_song_pptx(song)
        prs = Presentation(song)
        copy_slide(prs, prs.slides[0])
        delete_slide(prs, 1)
        out = self._path('same.pptx')
        prs.save(out)
        prs = Presentation(out)
        self.assertEqual(len(prs.slides), 2)
        _assert_all_relationships_resolve(self, prs)
        pic = next(sh for sh in prs.slides[1].shapes if sh.shape_type == 13)
        self.assertTrue(pic.image.blob.startswith(b'\x89PNG'))


if __name__ == '__main__':
    unittest.main()
