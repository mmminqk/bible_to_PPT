"""
pptx_generator.slide_utils

슬라이드 복제·이동·삭제 공통 모듈.

같은 프레젠테이션 안에서 슬라이드를 늘릴 때(generator)와
다른 PPT 파일의 슬라이드를 예배 템플릿에 끼워 넣을 때(pptx_merger) 모두 이 모듈을 쓴다.

복사할 때 지키는 원칙:
- 도형이 가리키는 관계(r:embed, r:link, r:id …)는 새 슬라이드의 관계 ID로 모두 바꾼다.
  바꾸지 못한 ID가 남으면 PowerPoint가 '복구' 메시지를 띄우거나 그림이 깨진다.
- 이미지·동영상·오디오처럼 하위 관계가 없는 파일은 내용을 복사해 새 파트로 만든다 (같은 내용은 한 번만).
- 하위 관계가 있는 개체(차트 등)는 다른 파일로 옮길 수 없으므로 해당 도형을 빼고 경고를 남긴다.
"""

import copy
import hashlib
import posixpath
import re

from lxml import etree
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI

R_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_R_PREFIX = '{%s}' % R_NS
_HYPERLINK_TAGS = {'hlinkClick', 'hlinkHover', 'hlinkMouseOver'}
_SKIP_RELTYPES = {RT.SLIDE_LAYOUT, RT.NOTES_SLIDE}
_BLANK_LAYOUT_NAMES = {'빈 화면', 'blank'}
_SHAPE_TAGS = {'sp', 'pic', 'grpSp', 'graphicFrame', 'cxnSp', 'contentPart', 'AlternateContent'}


# ─── 레이아웃 / 이동 / 삭제 ─────────────────────────────────────────────────
def blank_layout(prs):
    """빈 슬라이드용 레이아웃을 고른다. 이름이 '빈 화면'/'Blank'인 것 → 자리표시자가 가장 적은 것."""
    layouts = list(prs.slide_layouts)
    for layout in layouts:
        if layout.name.strip().lower() in _BLANK_LAYOUT_NAMES:
            return layout
    return min(layouts, key=lambda l: len(l.placeholders))


def add_empty_slide(prs):
    """빈 레이아웃으로 슬라이드를 추가하고, 레이아웃에서 따라온 자리표시자는 지운다."""
    slide = prs.slides.add_slide(blank_layout(prs))
    # python-pptx는 새 슬라이드 이름을 'slide{슬라이드 수 + 1}.xml'로 정한다.
    # 앞에서 슬라이드를 지웠다면 이미 있는 슬라이드와 이름이 겹쳐 같은 경로가 두 번 저장되므로,
    # 패키지에서 비어 있는 번호로 다시 정한다.
    slide.part.partname = prs.part.package.next_partname('/ppt/slides/slide%d.xml')
    for shape in list(slide.shapes):
        shape._element.getparent().remove(shape._element)
    return slide


def move_slide(prs, old_index, new_index):
    """슬라이드를 old_index에서 new_index로 옮긴다."""
    sld_id_lst = prs.slides._sldIdLst
    elem = list(sld_id_lst)[old_index]
    sld_id_lst.remove(elem)
    if new_index >= len(sld_id_lst):
        sld_id_lst.append(elem)
    else:
        sld_id_lst.insert(new_index, elem)


def delete_slide(prs, index):
    """슬라이드를 목록과 패키지에서 함께 지운다 (관계까지 끊어야 파일 안에 남지 않는다)."""
    sld_id_lst = prs.slides._sldIdLst
    sld_ids = list(sld_id_lst)
    if not 0 <= index < len(sld_ids):
        return
    r_id = sld_ids[index].rId
    sld_id_lst.remove(sld_ids[index])
    prs.part.drop_rel(r_id)


# ─── 다른 패키지의 파트 복사 ────────────────────────────────────────────────
def _partname_template(partname):
    """'/ppt/media/image3.png' -> '/ppt/media/image%d.png'"""
    directory, filename = posixpath.split(str(partname))
    stem, ext = posixpath.splitext(filename)
    stem = re.sub(r'\d+$', '', stem) or 'part'
    return posixpath.join(directory, f'{stem}%d{ext}')


class _PartCopier:
    """다른 패키지의 파트를 대상 패키지로 복사한다. 같은 내용은 한 번만 복사한다."""

    def __init__(self, target_package):
        self._package = target_package
        self._by_source = {}   # id(원본 파트) -> 복사된 파트
        self._by_digest = None  # (content_type, sha1) -> 대상 패키지의 파트

    def _digest_index(self):
        if self._by_digest is None:
            self._by_digest = {}
            for part in self._package.iter_parts():
                if not part.rels and not part.content_type.endswith('+xml'):
                    key = (part.content_type, hashlib.sha1(part.blob).hexdigest())
                    self._by_digest.setdefault(key, part)
        return self._by_digest

    def copy(self, source_part):
        """복사된 파트를 돌려준다. 하위 관계가 있어 옮길 수 없으면 None."""
        cached = self._by_source.get(id(source_part))
        if cached is not None:
            return cached
        if source_part.rels:
            return None
        blob = source_part.blob
        key = (source_part.content_type, hashlib.sha1(blob).hexdigest())
        index = self._digest_index()
        part = index.get(key)
        if part is None:
            partname = self._package.next_partname(_partname_template(source_part.partname))
            part = Part(PackURI(partname), source_part.content_type, self._package, blob)
            index[key] = part
        self._by_source[id(source_part)] = part
        return part


def _copier_for(prs):
    copier = getattr(prs, '_bible_part_copier', None)
    if copier is None:
        copier = _PartCopier(prs.part.package)
        prs._bible_part_copier = copier
    return copier


# ─── 관계 ID 치환 ────────────────────────────────────────────────────────────
def _unmapped(el, rid_map):
    """el 아래에 rid_map으로 바꿀 수 없는 r:* 참조가 있으면 True."""
    for node in el.iter(etree.Element):
        for attr, value in node.attrib.items():
            if attr.startswith(_R_PREFIX) and value and value not in rid_map:
                return True
    return False


def _remap_relationships(element, rid_map):
    """
    element 아래의 모든 r:* 속성을 rid_map으로 바꾼다.
    바꿀 수 없는 하이퍼링크는 링크만 지운다. 그 밖에 바꿀 수 없는 참조가 남으면 False.
    """
    for node in list(element.iter(etree.Element)):
        if etree.QName(node).localname in _HYPERLINK_TAGS and _unmapped(node, rid_map):
            node.getparent().remove(node)

    ok = True
    for node in element.iter(etree.Element):
        for attr, value in list(node.attrib.items()):
            if not attr.startswith(_R_PREFIX) or not value:
                continue
            if value in rid_map:
                node.set(attr, rid_map[value])
            else:
                ok = False
    return ok


def _shape_kind(element):
    """경고 문구에 쓸 도형 종류."""
    xml = etree.tostring(element, encoding='unicode')
    if 'drawingml/2006/chart' in xml:
        return '차트'
    if 'drawingml/2006/diagram' in xml:
        return 'SmartArt'
    if 'oleObj' in xml:
        return '포함된 개체(OLE)'
    return '일부 개체'


def _materialize_placeholder_position(new_shape, src_shape):
    """
    자리표시자는 위치를 레이아웃에서 물려받는데, 빈 레이아웃에 붙이면 그 정보가 사라진다.
    원본에서 계산된 위치·크기를 도형에 직접 적어 둔다.
    """
    try:
        if not src_shape.is_placeholder:
            return
        if new_shape._element.spPr is not None and new_shape._element.spPr.xfrm is not None:
            return
        left, top, width, height = src_shape.left, src_shape.top, src_shape.width, src_shape.height
        if None in (left, top, width, height):
            return
        new_shape.left, new_shape.top, new_shape.width, new_shape.height = left, top, width, height
    except Exception:
        pass


# ─── 슬라이드 복사 ───────────────────────────────────────────────────────────
def copy_slide(target_prs, src_slide, insert_index=None, warnings=None, source_name=''):
    """
    src_slide의 도형·그림·배경을 target_prs의 새 슬라이드로 복사한다.
    insert_index를 주면 그 위치로 옮긴다. 복사하지 못한 개체는 warnings 리스트에 적는다.
    반환: 새 슬라이드
    """
    new_slide = add_empty_slide(target_prs)
    same_package = src_slide.part.package is new_slide.part.package
    copier = None if same_package else _copier_for(target_prs)

    rid_map = {}
    for r_id, rel in src_slide.part.rels.items():
        if rel.is_external:
            rid_map[r_id] = new_slide.part.rels.get_or_add_ext_rel(rel.reltype, rel.target_ref)
            continue
        if rel.reltype in _SKIP_RELTYPES:
            continue
        if same_package:
            rid_map[r_id] = new_slide.part.relate_to(rel.target_part, rel.reltype)
            continue
        if rel.reltype == RT.SLIDE:
            continue  # 다른 파일의 슬라이드로 가는 링크는 옮길 수 없다
        part = copier.copy(rel.target_part)
        if part is not None:
            rid_map[r_id] = new_slide.part.relate_to(part, rel.reltype)

    skipped = []
    src_by_element = {id(shape._element): shape for shape in src_slide.shapes}
    sp_tree = new_slide.shapes._spTree
    for src_el in src_slide.shapes._spTree.iterchildren():
        if not isinstance(src_el.tag, str):
            continue
        if etree.QName(src_el).localname not in _SHAPE_TAGS:
            continue
        el = copy.deepcopy(src_el)
        if not _remap_relationships(el, rid_map):
            skipped.append(_shape_kind(el))
            continue
        sp_tree.insert_element_before(el, 'p:extLst')
        src_shape = src_by_element.get(id(src_el))
        if src_shape is not None:
            new_shape = next((s for s in new_slide.shapes if s._element is el), None)
            if new_shape is not None:
                _materialize_placeholder_position(new_shape, src_shape)

    src_bg = src_slide._element.xpath('./p:cSld/p:bg')
    if src_bg:
        bg = copy.deepcopy(src_bg[0])
        if _remap_relationships(bg, rid_map):
            for old in new_slide._element.xpath('./p:cSld/p:bg'):
                old.getparent().remove(old)
            new_slide._element.cSld.insert(0, bg)
        else:
            skipped.append('배경')

    if skipped and warnings is not None:
        where = f"'{source_name}' " if source_name else ''
        kinds = ', '.join(sorted(set(skipped)))
        warnings.append(f"{where}슬라이드의 {kinds}을(를) 옮기지 못했습니다.")

    if insert_index is not None:
        move_slide(target_prs, len(target_prs.slides) - 1, insert_index)
    return new_slide
