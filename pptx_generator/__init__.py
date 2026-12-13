"""
pptx_generator 패키지

성경 구절 주소 파싱, 텍스트 로드, PPT 슬라이드 생성 및 예배 통합 모듈을 제공합니다.
"""

from .constants import (
    BIBLE_BOOKS,
    EMPHASIS_BOLD,
    EMPHASIS_UNDERLINE,
    EMPHASIS_PATTERN,
    DEFAULT_STYLE,
    DEFAULT_BOLD_FONT,
    get_full_style,
    normalize_color,
)

from .parser import (
    BOOK_ABBR_MAP_KOR,
    BOOK_ABBR_MAP_ENG,
    BOOK_DB_KEY_MAP_ENG,
    ESV_DISPLAY_TO_RAW,
    ESV_RAW_TO_DISPLAY,
    book_abbr_map,
    bible_book_abbreviations,
    parse_emphasis_from_ref,
    process_text,
    split_semicolon_refs,
    parse_passages,
    parse_multi_refs_line,
    expand_ref_group,
    is_multi_verse_ref,
    is_quote_body,
    strip_quote_tag,
    parse_quote_content,
    is_responsive_body,
    normalize_responsive_line,
    parse_responsive_item,
    split_items,
)

from .loader import (
    resource_path,
    absolute_path,
    load_kor_bible,
    parse_scripture_file,
    lookup_cross_chapter_verses,
    estimate_slide_capacity,
    estimate_verse_lines,
    estimate_chunk_height_pt,
    partition_verses,
    extract_passages_grouped,
    extract_passages_grouped_eng,
    extract_passages_synchronized,
    should_unify_chunk,
    merge_labels,
    extract_with_canonical_labels,
    describe_missing_ref,
)

# generator / pptx_merger는 python-pptx를 불러오므로(약 0.4초) 실제로 쓸 때 불러온다.
# 구절 파싱·미리보기만 할 때는 python-pptx를 읽지 않는다.
_LAZY_EXPORTS = {
    'hex_to_rgb': 'generator',
    'duplicate_slide_with_blank_layout': 'generator',
    'move_slide': 'generator',
    'insert_black_slides': 'generator',
    'detect_shape_mapping': 'generator',
    'add_scripture_to_ppt': 'generator',
    'get_slide_tags': 'pptx_merger',
    'scan_template_slots': 'pptx_merger',
    'is_scripture_tag': 'pptx_merger',
    'merge_worship_ppt': 'pptx_merger',
}


def __getattr__(name):
    module_name = _LAZY_EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    import importlib
    value = getattr(importlib.import_module(f'.{module_name}', __name__), name)
    globals()[name] = value
    return value


__all__ = [
    # constants
    'BIBLE_BOOKS', 'EMPHASIS_BOLD', 'EMPHASIS_UNDERLINE', 'EMPHASIS_PATTERN',
    'DEFAULT_STYLE', 'DEFAULT_BOLD_FONT', 'get_full_style', 'normalize_color',
    # parser
    'BOOK_ABBR_MAP_KOR', 'BOOK_ABBR_MAP_ENG', 'BOOK_DB_KEY_MAP_ENG',
    'ESV_DISPLAY_TO_RAW', 'ESV_RAW_TO_DISPLAY', 'book_abbr_map', 'bible_book_abbreviations',
    'parse_emphasis_from_ref', 'process_text', 'split_semicolon_refs', 'parse_passages',
    'parse_multi_refs_line', 'expand_ref_group', 'is_multi_verse_ref',
    'is_quote_body', 'strip_quote_tag', 'parse_quote_content',
    'is_responsive_body', 'normalize_responsive_line', 'parse_responsive_item', 'split_items',
    # loader
    'resource_path', 'absolute_path', 'load_kor_bible', 'parse_scripture_file',
    'lookup_cross_chapter_verses', 'estimate_slide_capacity',
    'estimate_verse_lines', 'estimate_chunk_height_pt', 'partition_verses',
    'extract_passages_grouped', 'extract_passages_grouped_eng', 'extract_passages_synchronized',
    'should_unify_chunk', 'merge_labels', 'extract_with_canonical_labels', 'describe_missing_ref',
    # generator
    'hex_to_rgb', 'duplicate_slide_with_blank_layout', 'move_slide',
    'insert_black_slides', 'detect_shape_mapping', 'add_scripture_to_ppt',
    # merger
    'get_slide_tags', 'scan_template_slots', 'is_scripture_tag', 'merge_worship_ppt',
]
