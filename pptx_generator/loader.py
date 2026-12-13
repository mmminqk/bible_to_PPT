"""
pptx_generator.loader

성경 텍스트 DB(개역개정, ESV) 로드 및 캐싱,
구절 텍스트 추출, 슬라이드 글자수 기반 청킹 및 한/영 동기화 추출 모듈.
"""

import os
import sys
import re
import math
import pickle
from collections import defaultdict

from .constants import EMPHASIS_PATTERN
from .parser import (
    BOOK_ABBR_MAP_KOR,
    BOOK_ABBR_MAP_ENG,
    BOOK_DB_KEY_MAP_ENG,
    BOOK_FULLNAME_TO_ABBR,
    ESV_DISPLAY_TO_RAW,
    ESV_RAW_TO_DISPLAY,
    REF_PATTERN,
    REF_PATTERN_CHAP,
    CROSS_CHAP_PATTERN,
    parse_emphasis_from_ref,
    parse_passages,
    expand_ref_group,
)


# ─── 경로 유틸리티 ───────────────────────────────────────────────────────────
def resource_path(relative_path):
    """PyInstaller 환경과 일반 환경 모두 지원하는 리소스 경로 반환."""
    base = getattr(sys, '_MEIPASS', os.path.abspath('.'))
    return os.path.join(base, relative_path)


def absolute_path(file_path):
    """절대경로이면 그대로, 아니면 현재 경로 기준으로 반환."""
    return file_path if os.path.isabs(file_path) else os.path.abspath(file_path)


# ─── pkl 캐시 유틸리티 ──────────────────────────────────────────────────────
# 데이터 구조나 파싱 규칙이 바뀌면 올린다. 파일 이름에 들어가므로 예전 캐시는 쓰이지 않는다.
#   v2: ESV 절을 절 번호 위치에 저장 (빈 절/누락 절 때문에 뒤 절이 밀리던 문제 수정),
#       개역개정 파일을 파일 이름의 책 이름으로 매칭
#   v3: ESV 절 번호를 개역개정 체계에 맞춤 (_ESV_TO_KOR_VERSIFICATION)
CACHE_VERSION = 3


def _cache_path(directory, name):
    return os.path.join(directory, f'_cache_{name}_v{CACHE_VERSION}.pkl')


def _is_cache_valid(pkl_path, *source_paths):
    """pkl 파일이 존재하고 모든 소스 파일보다 최신이면 True."""
    if not os.path.exists(pkl_path):
        return False
    pkl_mtime = os.path.getmtime(pkl_path)
    return all(os.path.getmtime(p) <= pkl_mtime for p in source_paths if os.path.exists(p))


def _load_pkl(pkl_path):
    """캐시를 읽는다. 손상되었거나 읽을 수 없으면 None."""
    try:
        with open(pkl_path, 'rb') as f:
            return pickle.load(f)
    except Exception:
        return None


def _save_pkl(pkl_path, data):
    """캐시를 임시 파일에 쓴 뒤 교체한다 (동시에 읽는 프로세스가 반쯤 쓴 파일을 보지 않도록)."""
    tmp_path = f'{pkl_path}.{os.getpid()}.tmp'
    try:
        with open(tmp_path, 'wb') as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp_path, pkl_path)
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


# ─── 성경 데이터 로딩 ────────────────────────────────────────────────────────
def read_files_in_directory(directory):
    """디렉터리 내 .txt 파일을 순서대로 읽어 내용 리스트 반환."""
    contents = []
    for filename in sorted(os.listdir(directory)):
        if filename.endswith('.txt'):
            with open(os.path.join(directory, filename), 'r', encoding='utf-8') as f:
                contents.append(f.read())
    return contents


def _book_name_from_filename(filename):
    """'1-01창세기.txt' -> '창세기'"""
    stem = os.path.splitext(filename)[0]
    return re.sub(r'^[\d\s._-]+', '', stem).strip()


def _read_kor_books(directory, bible_books):
    """
    {책 이름: 원문 텍스트}를 만든다.
    파일 이름에 책 이름이 들어 있으면(예: '1-01창세기.txt') 그 이름으로 짝짓고,
    그렇지 않은 파일 구성이면 예전처럼 정렬 순서대로 bible_books와 짝짓는다.
    """
    filenames = [f for f in sorted(os.listdir(directory)) if f.endswith('.txt')]
    names = [_book_name_from_filename(f) for f in filenames]
    known = set(bible_books)
    if not all(n in known for n in names):
        names = list(bible_books)
    books = {}
    for name, filename in zip(names, filenames):
        with open(os.path.join(directory, filename), 'r', encoding='utf-8') as f:
            books[name] = f.read()
    return books


def split_and_format_verses(bible_dict):
    """bible_dict(책이름→원문 텍스트)를 {책: [[절문자열, ...], ...]} 구조로 변환."""
    result = {}
    for book, raw in bible_dict.items():
        chapter_map = defaultdict(list)
        for line in raw.splitlines():
            m = re.match(r'[가-힣]+(\d+):(\d+)\s+(.*)', line)
            if m:
                chapter_map[m.group(1)].append(f"{m.group(2)} {m.group(3)}")
            elif re.match(r'^\d+:\d+\s+', line):
                m2 = re.match(r'^(\d+):(\d+)\s+(.*)', line)
                if m2:
                    chapter_map[m2.group(1)].append(f"{m2.group(2)} {m2.group(3)}")
        result[book] = [verses for _, verses in sorted(chapter_map.items(), key=lambda x: int(x[0]))]
    return result


def load_kor_bible(directory, bible_books):
    """
    개역개정 성경 로드. directory/_cache_kor_v{N}.pkl 캐시를 쓰고, txt가 바뀌면 다시 파싱한다.
    반환: {책 이름: [[절 문자열, ...] (장별), ...]}
    """
    pkl_path = _cache_path(directory, 'kor')
    txt_files = [
        os.path.join(directory, f)
        for f in sorted(os.listdir(directory))
        if f.endswith('.txt')
    ]
    if _is_cache_valid(pkl_path, *txt_files):
        cached = _load_pkl(pkl_path)
        if isinstance(cached, dict):
            return cached

    formatted = split_and_format_verses(_read_kor_books(directory, bible_books))
    _save_pkl(pkl_path, formatted)
    return formatted


def _ensure_esv_aliases(data):
    """ESV 데이터 딕셔너리에 표시용 약어 키(예: '1 Cor', 'John', 'Ruth')가 없으면 raw 키로부터 채워넣는다."""
    if not isinstance(data, dict):
        return
    for raw_key, disp_key in ESV_RAW_TO_DISPLAY.items():
        if raw_key in data and disp_key not in data:
            data[disp_key] = data[raw_key]


def _get_chapter_data(data, book_name):
    """
    data 딕셔너리에서 book_name에 해당하는 장 데이터 리스트를 반환.
    표시용 약어('1 Cor', 'John') 및 raw 식별자('1Co', 'Joh') 모두 안전하게 조회.
    """
    if not data or not book_name:
        return []
    res = data.get(book_name)
    if res is not None:
        return res
    raw_key = ESV_DISPLAY_TO_RAW.get(book_name)
    if raw_key and raw_key in data:
        return data[raw_key]
    return []


# ESV 원문에서 '본문 없음'을 뜻하는 표기 (예: Mat 18:11 (None)). 빈 절로 취급한다.
_ESV_EMPTY_MARKERS = {'', '(None)', '(none)', '(Empty)'}

# 개역개정과 ESV의 절 번호 체계가 다른 곳. 구절 주소는 개역개정 번호로 입력되므로
# ESV 쪽을 개역개정 번호에 맞춰 다시 묶는다: {(ESV 책, 장): {개역개정 절: (합칠 ESV 절, ...)}}
#   고후 13:  개역개정 11절 = ESV 11-12절 (입맞춤 문안까지), 12절 = ESV 13절, 13절(축도) = ESV 14절, 14절 없음
_ESV_TO_KOR_VERSIFICATION = {
    ('2Co', 13): {11: (11, 12), 12: (13,), 13: (14,), 14: ()},
}


def _apply_kor_versification(raw):
    """raw[book][chap][verse] = text 형태의 ESV 데이터를 개역개정 절 번호로 다시 묶는다."""
    for (book, chap), mapping in _ESV_TO_KOR_VERSIFICATION.items():
        verses = raw.get(book, {}).get(chap)
        if not verses:
            continue
        original = dict(verses)
        for kor_v, esv_vs in mapping.items():
            parts = [original.get(v, '') for v in esv_vs]
            verses[kor_v] = ' '.join(t for t in parts if t not in _ESV_EMPTY_MARKERS)


def parse_scripture_file(file_path):
    """
    ESV 성경 텍스트 파일 로드. 같은 폴더의 _cache_esv_v{N}.pkl 캐시를 쓴다.

    각 절은 리스트의 (절 번호 - 1) 위치에 놓인다. 본문이 없는 절(ESV가 생략한 절, 예: 마 17:21)이나
    원문 파일에 빠진 절은 빈 문자열('')로 두어, 뒤따르는 절이 앞으로 밀리지 않게 한다.
    """
    pkl_path = _cache_path(os.path.dirname(file_path), 'esv')
    if _is_cache_valid(pkl_path, file_path):
        cached = _load_pkl(pkl_path)
        if isinstance(cached, dict):
            _ensure_esv_aliases(cached)
            return cached

    pattern = re.compile(r'^([A-Za-z0-9]+\.?)\s+(\d+):(\d+)(?:\s+(.*))?$')
    raw = defaultdict(lambda: defaultdict(dict))
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            m = pattern.match(line.strip())
            if m:
                book, chap, verse, text = m.groups()
                raw[book][int(chap)][int(verse)] = (text or '').strip()
    _apply_kor_versification(raw)

    def _chapter_list(verses):
        if not verses:
            return []
        return [
            f"{v} {verses[v]}" if verses.get(v, '') not in _ESV_EMPTY_MARKERS else ''
            for v in range(1, max(verses) + 1)
        ]

    result = {
        book: [_chapter_list(chapters.get(i, {})) for i in range(1, max(chapters) + 1)]
        for book, chapters in raw.items()
    }
    _ensure_esv_aliases(result)
    _save_pkl(pkl_path, result)
    return result


# ─── 구절 조회 내부 헬퍼 ───────────────────────────────────────────────────
def _compress_verse_nums(nums):
    """[14,22,23,24,25] -> '14, 22-25' (연속 구간을 범위로 압축)."""
    parts = []
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        parts.append(f"{nums[i]}-{nums[j]}" if j > i else str(nums[i]))
        i = j + 1
    return ', '.join(parts)


def _rebuild_chunk_label(label, chunk_verses):
    """단일 장 라벨('책 장:...')을 청크에 포함된 절 번호 기준으로 재생성. 불가하면 None."""
    m = re.match(r'^([^\n:]+\s+\d+):', label)
    if not m or not chunk_verses:
        return None
    nums = []
    for v in chunk_verses:
        tok = v.split()[0] if v.split() else ''
        if tok.isdigit():
            nums.append(int(tok))
    if not nums:
        return None
    return f"{m.group(1)}:{_compress_verse_nums(nums)}\n"


def _resolve_verse_nums(verses_str):
    """'1-3', '1,3', '14, 22-25' 등 쉼표/범위 혼합 절 표기를 숫자 리스트와 라벨 접미사로 변환."""
    verses_str = verses_str.strip()
    nums = []
    try:
        for tok in (t.strip() for t in verses_str.split(',')):
            if not tok:
                continue
            m = re.match(r'^(\d+)\s*-\s*(\d+)$', tok)
            if m:
                start, end = int(m.group(1)), int(m.group(2))
                if start > end:
                    raise _RangeOrderError(tok)
                nums.extend(range(start, end + 1))
            else:
                nums.append(int(tok))
    except _RangeOrderError as e:
        raise ValueError(f"절 범위의 앞 번호가 뒤 번호보다 큽니다: '{e}'") from None
    except ValueError:
        raise ValueError(f"절 번호를 파싱할 수 없습니다: '{verses_str}'") from None
    if not nums:
        raise ValueError(f"절 번호를 파싱할 수 없습니다: '{verses_str}'")
    return nums, _compress_verse_nums(nums)


class _RangeOrderError(Exception):
    pass


def _resolve_book(abbr, book_map):
    """약어('창') 또는 전체 이름('창세기')을 book_map의 책 이름으로 바꾼다. 모르면 그대로 돌려준다."""
    if abbr in book_map:
        return book_map[abbr]
    short = BOOK_FULLNAME_TO_ABBR.get(abbr)
    if short and short in book_map:
        return book_map[short]
    return abbr


def _join_verses(verses):
    """빈 절(ESV 생략 절 등)을 빼고 줄바꿈으로 잇는다."""
    return '\n'.join(v for v in verses if v and v.strip())


def _topic_particle(word):
    """받침 유무에 따라 '은'/'는'을 고른다. 한글로 끝나지 않으면 '은(는)'."""
    if not word:
        return '은(는)'
    code = ord(word[-1]) - 0xAC00
    if not 0 <= code <= 11171:
        return '은(는)'
    return '은' if code % 28 else '는'


def describe_missing_ref(data, ref, book_map):
    """
    구절을 찾지 못한 이유를 사용자에게 보여 줄 문장으로 만든다.
    예: '창세기는 50장까지 있습니다', '창세기 1장은 31절까지 있습니다'
    """
    clean, _ = parse_emphasis_from_ref(ref)
    clean = clean.strip()
    try:
        passages = parse_passages(clean) if ';' in clean else [clean]
    except ValueError as e:
        return str(e)

    for p in passages:
        p = p.strip()
        m_cross = CROSS_CHAP_PATTERN.match(p)
        m = m_cross or REF_PATTERN.match(p) or REF_PATTERN_CHAP.match(p)
        if not m:
            return f"'{p}'를 구절 주소로 읽을 수 없습니다"
        abbr, chapter = m.group(1), int(m.group(2))
        book = _resolve_book(abbr, book_map)
        chapters = _get_chapter_data(data, book)
        if not chapters:
            return f"'{abbr}'은(는) 알 수 없는 성경 약어입니다"

        if m_cross:
            ch_checks = [(chapter, int(m_cross.group(3))), (int(m_cross.group(4)), int(m_cross.group(5)))]
        elif m.re is REF_PATTERN:
            try:
                nums, _ = _resolve_verse_nums(m.group(3))
            except ValueError as e:
                return str(e)
            ch_checks = [(chapter, max(nums))]
        else:
            ch_checks = [(chapter, None)]

        for ch, verse in ch_checks:
            if ch < 1:
                return "장 번호는 1부터 시작합니다"
            if ch > len(chapters):
                return f"{book}{_topic_particle(book)} {len(chapters)}장까지 있습니다"
            if verse is not None and verse < 1:
                return "절 번호는 1부터 시작합니다"
            if verse is not None and verse > len(chapters[ch - 1]):
                return f"{book} {ch}장은 {len(chapters[ch - 1])}절까지 있습니다"
    return f"'{clean}' 구절을 찾을 수 없습니다"


def lookup_cross_chapter_verses(bible_data, book_name, ch1, v1, ch2, v2):
    """
    장을 넘어가는 범위(예: 창 1:31-2:3)의 구절을 장별로 분리하여
    [(label1, texts1), (label2, texts2), ...] 형식으로 반환.
    """
    results = []
    for ch in range(int(ch1), int(ch2) + 1):
        chap_idx = ch - 1
        chap_data = _get_chapter_data(bible_data, book_name)
        if chap_idx < 0 or chap_idx >= len(chap_data) or not chap_data[chap_idx]:
            continue
        verses_in_chap = chap_data[chap_idx]

        if ch == int(ch1) and ch == int(ch2):
            start_v, end_v = int(v1), int(v2)
        elif ch == int(ch1):
            start_v, end_v = int(v1), len(verses_in_chap)
        elif ch == int(ch2):
            start_v, end_v = 1, int(v2)
        else:
            start_v, end_v = 1, len(verses_in_chap)

        texts = [verses_in_chap[v - 1] for v in range(max(start_v, 1), min(end_v, len(verses_in_chap)) + 1)]
        if any(texts):
            label_verses = str(start_v) if start_v == end_v else f"{start_v}-{end_v}"
            label = f"{book_name} {ch}:{label_verses}\n"
            results.append((label, texts))
    return results


def _lookup_verses(data, abbr, chapter, verses_str, book_map):
    book = _resolve_book(abbr, book_map)
    chapter_idx = int(chapter) - 1
    chapter_data = _get_chapter_data(data, book)
    if chapter_idx < 0 or chapter_idx >= len(chapter_data):
        return []

    chapter_content = chapter_data[chapter_idx]
    verse_nums, label_suffix = _resolve_verse_nums(verses_str)
    valid = [v for v in verse_nums if 1 <= v <= len(chapter_content)]
    if not any(chapter_content[v - 1] for v in valid):
        return []

    # 서로 이어지지 않는 구절(예: 14, 22-25)은 별도 항목(슬라이드)으로 분리
    segments, cur = [], [valid[0]]
    for v in valid[1:]:
        if v == cur[-1] + 1:
            cur.append(v)
        else:
            segments.append(cur)
            cur = [v]
    segments.append(cur)

    return [
        (f"{book} {chapter}:{_compress_verse_nums(seg)}\n", [chapter_content[v - 1] for v in seg])
        for seg in segments
    ]


def _lookup_whole_chapter(data, abbr, chapter, book_map):
    """장 전체 구절을 (label, [절텍스트]) 형식으로 반환."""
    book = _resolve_book(abbr, book_map)
    chapter_idx = int(chapter) - 1
    chapter_data = _get_chapter_data(data, book)
    if chapter_idx < 0 or chapter_idx >= len(chapter_data):
        return []
    verses = chapter_data[chapter_idx]
    if not any(verses):
        return []
    label = f"{book} {chapter}:1-{len(verses)}\n"
    return [(label, verses)]


def _extract_ref(data, ref, book_map):
    """
    단일 구절 참조(ref)에서 [(label, [절텍스트]), ...] 목록을 반환.
    '책 장:절', '책 장:절범위', '책 장' (장 전체), 장 넘김 범위 모두 지원.
    """
    clean_ref, _ = parse_emphasis_from_ref(ref)

    if ';' in clean_ref:
        results = []
        for p in parse_passages(clean_ref):
            m_cross = CROSS_CHAP_PATTERN.match(p.strip())
            if m_cross:
                book, ch1, v1, ch2, v2 = m_cross.groups()
                real_book = _resolve_book(book, book_map)
                results.extend(lookup_cross_chapter_verses(data, real_book, ch1, v1, ch2, v2))
                continue
            m = REF_PATTERN.match(p)
            if m:
                results.extend(_lookup_verses(data, *m.groups(), book_map))
                continue
            m_chap = REF_PATTERN_CHAP.match(p.strip())
            if m_chap:
                results.extend(_lookup_whole_chapter(data, m_chap.group(1), m_chap.group(2), book_map))
        return results

    # 장 넘김 형식
    m_cross = CROSS_CHAP_PATTERN.match(clean_ref.strip())
    if m_cross:
        book, ch1, v1, ch2, v2 = m_cross.groups()
        real_book = _resolve_book(book, book_map)
        return lookup_cross_chapter_verses(data, real_book, ch1, v1, ch2, v2)

    # 책+장+절 형식
    m = REF_PATTERN.match(clean_ref.strip())
    if m:
        return _lookup_verses(data, *m.groups(), book_map)

    # 책+장 형식 (장 전체)
    m_chap = REF_PATTERN_CHAP.match(clean_ref.strip())
    if m_chap:
        return _lookup_whole_chapter(data, m_chap.group(1), m_chap.group(2), book_map)

    return []


# ─── 슬라이드 텍스트박스 물리 치수 및 줄바꿈/높이 기반 청킹 ─────────────────────
# template.pptx (13.333" x 7.500") 기준:
# - kor_body: top=0.45" (32.4pt), width=7.93" (571.0pt, 좌우 여백 제외 유효 폭 567.0pt)
# - eng_body: top=4.37" (314.6pt), width=7.93" (영문 단어 줄바꿈 여유 폭 550.0pt)
# - kor_body ~ eng_body 간 수직 가용 거리: 3.92" (282.2pt)
# - eng_body ~ 슬라이드 하단(7.50") 간 수직 가용 거리: 3.13" (225.4pt)
KOR_BASE_CAPACITY = 200  # 한글 26pt 기준 약 180~200자 (최대 7줄)
ENG_BASE_CAPACITY = 400  # 영어 18pt 기준 약 360~400자 (최대 8줄)

# PowerPoint 실제 렌더링 줄바꿈 유효 폭 (창세기 1장 실측 캘리브레이션:
# 한글 26pt 기준 위첨자 포함 한 줄 약 20~21음절 + 공백 5~6개 = 548pt에서 줄바꿈 발생)
KOR_LINE_WIDTH_PT = 548.0
ENG_LINE_WIDTH_PT = 545.0

# PowerPoint 실제 수직 줄간격(line_spacing=1.15 -> 글리프 기본 높이 1.22*fs * 1.15 = 1.40*fs/줄) 기준:
# - 한글 26pt: 7줄 = 257~266pt (영어 박스와 겹치지 않는 최대 줄 수), 8줄 = 293.5pt+ (영어 박스와 침범/오버랩 발생)
# - 영어 18pt: 8줄 = 205~211pt (하단 여백 내 최대 줄 수), 9줄 = 233.6pt+ (슬라이드 하단 밖으로 넘침)
KOR_TARGET_HEIGHT_PT  = 264.0  # 평상시 목표 채움 높이 (한글 26pt 기준 최대 7줄)
KOR_CEILING_HEIGHT_PT = 268.0  # 탄력적 물리 상한 (7줄 5단락까지 허용, 8줄 이상은 원천 차단)

ENG_TARGET_HEIGHT_PT  = 209.0  # 평상시 영문 목표 채움 높이 (영어 18pt 기준 최대 8줄)
ENG_CEILING_HEIGHT_PT = 214.0  # 탄력적 물리 상한 (8줄 4단락까지 허용, 9줄 이상은 원천 차단)

# 한 절(단락 하나)이 이 높이를 넘으면 그 절을 여러 슬라이드로 나눈다. 위 실측 거리 그대로:
# - 한글: kor_body 위쪽 ~ eng_body 위쪽 282.2pt (넘으면 영어 상자와 겹침)
# - 영어: eng_body 위쪽 ~ 슬라이드 아래쪽 225.4pt (넘으면 슬라이드 밖으로 나감)
KOR_MAX_HEIGHT_PT = 282.0
ENG_MAX_HEIGHT_PT = 225.0


def estimate_slide_capacity(font_size, is_english=False):
    """폰트 크기에 따른 슬라이드 본문 용량(글자 수) 추정."""
    base_cap = ENG_BASE_CAPACITY if is_english else KOR_BASE_CAPACITY
    base_size = 18 if is_english else 26
    if not font_size or font_size <= 0:
        font_size = base_size
    return round(base_cap * (base_size / font_size) ** 2)


def _char_em_width(ch):
    """나눔스퀘어 네오(Bold/Regular) 실측 글리프 폭(em 비율) 반환."""
    o = ord(ch)
    if ch == ' ':
        return 0.246
    if ch in '.,!?;:\'"()[]{}<>-·':
        return 0.258
    if 0xAC00 <= o <= 0xD7A3 or 0x3130 <= o <= 0x318F or 0x4E00 <= o <= 0x9FFF:
        return 0.935
    if 'A' <= ch <= 'Z':
        return 0.640
    if 'a' <= ch <= 'z':
        return 0.520
    if '0' <= ch <= '9':
        return 0.477
    return 0.520


def estimate_verse_lines(verse_text, font_size=26, is_english=False):
    """
    단일 절(단락)이 PowerPoint 텍스트박스에서 실제로 차지하는 줄(line) 수를 계산.
    - 절 번호("4 ")는 generator._fill_slide에서 위첨자("⁴ ")로 변환되므로 위첨자 폭 적용
    - 한글은 글자 단위 줄바꿈(eaLnBrk=1), 영어는 단어(공백) 단위 줄바꿈 시뮬레이션
    """
    if not verse_text or not verse_text.strip():
        return 0
    if not font_size or font_size <= 0:
        font_size = 18 if is_english else 26

    s = verse_text.strip()
    parts = s.split(' ', 1)
    if len(parts) == 2 and parts[0].isdigit():
        num_str, body = parts[0], parts[1]
        prefix_w = (len(num_str) * 0.423 + 0.246) * font_size
    else:
        body = s
        prefix_w = 0.0

    if not is_english:
        total_w = prefix_w + sum(_char_em_width(c) for c in body) * font_size
        return max(1, math.ceil(total_w / KOR_LINE_WIDTH_PT))
    else:
        total_w = prefix_w + sum(_char_em_width(c) for c in body) * font_size
        char_lines = max(1, math.ceil(total_w / ENG_LINE_WIDTH_PT))
        words = body.split(' ')
        word_lines = 1
        cur_w = prefix_w
        space_w = 0.246 * font_size
        for w in words:
            ww = sum(_char_em_width(c) for c in w) * font_size
            if cur_w <= prefix_w and word_lines == 1:
                cur_w += ww
            elif cur_w + space_w + ww <= ENG_LINE_WIDTH_PT + 10.0:
                cur_w += space_w + ww
            else:
                word_lines += 1
                cur_w = ww
        return max(char_lines, word_lines)


def estimate_chunk_height_pt(line_counts, font_size=26):
    """
    슬라이드에 배치될 절들의 줄 수 리스트(line_counts)로부터
    PowerPoint 텍스트박스에서 차지하는 실제 수직 높이(pt)를 계산.
    - 상하 내부 여백(margin_top=2pt, margin_bottom=2pt): 4.0pt
    - PowerPoint의 단일 줄 기본 높이(WinAscent+WinDescent ≈ 1.22*fs)에
      줄간격(line_spacing=1.15) 적용 시 줄당 수직 증가폭 = 1.40*fs
    - 단락 간격(space_after=3pt): (단락 수 - 1) * 3.0pt
    """
    if not line_counts:
        return 0.0
    total_lines = sum(line_counts)
    if total_lines == 0:
        return 0.0
    if not font_size or font_size <= 0:
        font_size = 26
    n_paras = len(line_counts)
    lines_h = font_size * (1.22 + 1.40 * (total_lines - 1))
    return 4.0 + lines_h + max(0, n_paras - 1) * 3.0


def partition_verses(k_texts, e_texts=None, kor_cap=None, eng_cap=None, kor_font_size=26, eng_font_size=18):
    """
    구절 리스트(한글 및/또는 영어)를 실제 텍스트박스 줄바꿈 및 수직 높이(pt) 기반으로 분할.

    핵심 설계 원칙:
    1) 공백 최소화 및 슬라이드 수 절감 (Dense Height Packing):
       글자 수를 인위적으로 균등 배분하느라 앞 슬라이드를 비우지 않고,
       한글 텍스트박스와 영어 텍스트박스 사이의 가용 수직 높이(KOR_TARGET_HEIGHT_PT / ENG_TARGET_HEIGHT_PT)까지
       각 슬라이드를 밀도 있게 채워 전체 슬라이드 수를 최소화합니다.
    2) 탄력적 상한 흡수 (Elastic Ceiling Absorption):
       마지막에 짧은 1절이 남거나(is_last_verse), 첫 절이 짧은데 다음 절이 들어올 때(cur_is_single_short)
       일반 목표 높이를 살짝 넘더라도 텍스트박스가 겹치지 않는 물리적 상한(KOR_CEILING_HEIGHT_PT / ENG_CEILING_HEIGHT_PT)
       이내라면 현재 슬라이드에 그대로 흡수하여 불필요한 추가 슬라이드 생성을 원천 차단합니다.
    3) 불가피한 분할 시 마지막 고아 절 보정 (Last-Slide Orphan Guard):
       물리적 상한을 초과하여 새 슬라이드가 불가피할 때에만, 마지막 슬라이드에 짧은 1절(<=2줄)만 남고
       직전 슬라이드에 3절 이상이 있다면 직전 슬라이드의 마지막 1절을 넘겨 고아 슬라이드를 방지합니다.

    반환값: [[0, 1, 2], [3, 4], ...] (각 슬라이드에 포함될 절 인덱스 목록)
    """
    n = max(len(k_texts) if k_texts else 0, len(e_texts) if e_texts else 0)
    if n == 0:
        return []
    if n == 1:
        return [[0]]

    has_k = bool(k_texts)
    has_e = bool(e_texts)

    k_fs = float(kor_font_size) if (kor_font_size and kor_font_size > 0) else 26.0
    e_fs = float(eng_font_size) if (eng_font_size and eng_font_size > 0) else 18.0

    # kor_cap / eng_cap이 명시적으로 전달된 경우(테스트 또는 커스텀 용량 제어), 비례 스케일 반영
    k_scale = (kor_cap / KOR_BASE_CAPACITY) if (kor_cap is not None and kor_font_size == 26) else 1.0
    e_scale = (eng_cap / ENG_BASE_CAPACITY) if (eng_cap is not None and eng_font_size == 18) else 1.0

    k_lines = [estimate_verse_lines(k_texts[i], k_fs, False) if (has_k and i < len(k_texts)) else 0 for i in range(n)]
    e_lines = [estimate_verse_lines(e_texts[i], e_fs, True) if (has_e and i < len(e_texts)) else 0 for i in range(n)]

    def fits(indices, use_ceiling=False):
        k_lim = (KOR_CEILING_HEIGHT_PT if use_ceiling else KOR_TARGET_HEIGHT_PT) * k_scale
        e_lim = (ENG_CEILING_HEIGHT_PT if use_ceiling else ENG_TARGET_HEIGHT_PT) * e_scale
        if has_k:
            kh = estimate_chunk_height_pt([k_lines[i] for i in indices], k_fs)
            if kh > k_lim:
                return False
        if has_e:
            eh = estimate_chunk_height_pt([e_lines[i] for i in indices], e_fs)
            if eh > e_lim:
                return False
        return True

    chunks = []
    cur = []
    i = 0
    while i < n:
        candidate = cur + [i]
        if not cur or fits(candidate, use_ceiling=False):
            cur.append(i)
            i += 1
        else:
            cur_is_single_short = (
                len(cur) == 1
                and (not has_k or k_lines[cur[0]] <= 2)
                and (not has_e or e_lines[cur[0]] <= 2)
            )
            is_last_verse = (n - i == 1)
            if (is_last_verse or cur_is_single_short) and fits(candidate, use_ceiling=True):
                cur.append(i)
                i += 1
            else:
                chunks.append(cur)
                cur = [i]
                i += 1
    if cur:
        chunks.append(cur)

    # 사후 보정: 마지막 슬라이드에 1절만 남았을 때
    if len(chunks) >= 2 and len(chunks[-1]) == 1:
        last_idx = chunks[-1][0]
        # 1순위: 직전 슬라이드의 물리 상한(ceiling) 내에 흡수 가능하면 병합하여 슬라이드 수 감소
        if fits(chunks[-2] + [last_idx], use_ceiling=True):
            chunks[-2].append(last_idx)
            chunks.pop()
        # 2순위: 물리 상한을 넘어 병합이 불가능하고, 마지막 절이 단독(<=3줄)이며
        # 직전 슬라이드에 3절 이상이 있어 앞 슬라이드를 비우지 않고도 1절을 나눌 수 있는 경우
        elif len(chunks[-2]) >= 3:
            is_short_orphan = (
                (not has_k or k_lines[last_idx] <= 3)
                and (not has_e or e_lines[last_idx] <= 3)
            )
            if is_short_orphan:
                moved = chunks[-2][-1]
                if fits([moved, last_idx], use_ceiling=False):
                    chunks[-2].pop()
                    chunks[-1].insert(0, moved)

    return chunks


# ─── 한 절이 너무 길 때 여러 슬라이드로 나누기 ─────────────────────────────────
# 문장 끝 → 쉼표 등 구 단위 → 낱말 순으로, 슬라이드에 들어가는 가장 큰 단위에서 나눈다.
_SPLIT_LEVELS = (
    re.compile(r'(?<=[.!?。])\s+'),
    re.compile(r'(?<=[.!?。,;:])\s+'),
    re.compile(r'\s+'),
)
_MAX_VERSE_PARTS = 12


def _default_font_size(font_size, is_english):
    return float(font_size) if (font_size and font_size > 0) else (18.0 if is_english else 26.0)


def _max_lines_per_slide(font_size, is_english):
    """한 절이 텍스트박스를 넘치지 않고 들어가는 최대 줄 수 (실측 가용 높이 기준)."""
    limit = ENG_MAX_HEIGHT_PT if is_english else KOR_MAX_HEIGHT_PT
    lines = 1
    while lines < 100 and estimate_chunk_height_pt([lines + 1], font_size) <= limit:
        lines += 1
    return lines


def _split_verse_number(verse):
    tokens = verse.split(' ', 1)
    if len(tokens) == 2 and tokens[0].isdigit():
        return tokens[0], tokens[1]
    return '', verse


def _text_width(text, font_size):
    return sum(_char_em_width(c) for c in text) * font_size


def _balanced_groups(units, n, font_size):
    """units를 순서대로 n개 묶음으로 나눌 때 가장 긴 묶음의 폭이 최소가 되도록 나눈다."""
    m = len(units)
    widths = [_text_width(u, font_size) for u in units]
    prefix = [0.0]
    for w in widths:
        prefix.append(prefix[-1] + w)
    INF = float('inf')
    # best[k][j]: 앞 j개 단위를 k개 묶음으로 나눌 때 가장 긴 묶음 폭의 최솟값
    best = [[INF] * (m + 1) for _ in range(n + 1)]
    cut = [[0] * (m + 1) for _ in range(n + 1)]
    best[0][0] = 0.0
    for k in range(1, n + 1):
        for j in range(k, m + 1):
            for i in range(k - 1, j):
                cost = max(best[k - 1][i], prefix[j] - prefix[i])
                if cost < best[k][j]:
                    best[k][j] = cost
                    cut[k][j] = i
    bounds = []
    j = m
    for k in range(n, 0, -1):
        i = cut[k][j]
        bounds.append((i, j))
        j = i
    return [' '.join(units[i:j]) for i, j in reversed(bounds)]


def split_long_verse(verse, n_parts, font_size, is_english=False):
    """
    한 절을 정확히 n_parts개의 조각으로 나눈다. 각 조각 앞에는 절 번호를 붙인다(위첨자 표시용).
    나눌 단위가 모자라면 빈 문자열로 채운다.
    """
    if n_parts <= 1 or not verse or not verse.strip():
        return [verse] + [''] * max(0, n_parts - 1)
    fs = _default_font_size(font_size, is_english)
    max_lines = _max_lines_per_slide(fs, is_english)
    num, body = _split_verse_number(verse.strip())

    def with_num(part):
        return f"{num} {part}" if num else part

    parts = None
    for pattern in _SPLIT_LEVELS:
        units = [u for u in pattern.split(body) if u]
        if len(units) < n_parts:
            continue
        parts = [with_num(p) for p in _balanced_groups(units, n_parts, fs)]
        if all(estimate_verse_lines(p, fs, is_english) <= max_lines for p in parts):
            return parts
    if parts is None:
        # 낱말 수가 n_parts보다 적은 경우: 낱말 하나씩 놓고 나머지는 빈 조각
        units = body.split()
        parts = [with_num(u) for u in units] + [''] * (n_parts - len(units))
    return parts


def verse_parts_needed(verse, font_size, is_english=False):
    """한 절을 슬라이드 몇 장에 나눠야 텍스트박스를 넘치지 않는지 계산한다."""
    if not verse or not verse.strip():
        return 1
    fs = _default_font_size(font_size, is_english)
    max_lines = _max_lines_per_slide(fs, is_english)
    lines = estimate_verse_lines(verse, fs, is_english)
    if lines <= max_lines:
        return 1
    n = max(2, math.ceil(lines / max_lines))
    while n < _MAX_VERSE_PARTS:
        parts = split_long_verse(verse, n, fs, is_english)
        if all(estimate_verse_lines(p, fs, is_english) <= max_lines for p in parts):
            return n
        n += 1
    return _MAX_VERSE_PARTS


def _chunk_and_append(result, label, merged_verses, emphases, font_size=None, is_english=False):
    """실제 줄바꿈 및 텍스트박스 수직 높이 기반으로 슬라이드를 분할하여 result에 추가."""
    if not merged_verses:
        return
    fs = _default_font_size(font_size, is_english)

    if is_english:
        chunk_indices = partition_verses(None, merged_verses, eng_font_size=fs)
    else:
        chunk_indices = partition_verses(merged_verses, None, kor_font_size=fs)
    multi = len(chunk_indices) > 1

    for idx in chunk_indices:
        chunk = [merged_verses[i] for i in idx]
        chunk_label = (_rebuild_chunk_label(label, chunk) or label) if multi else label
        if len(chunk) == 1:
            n = verse_parts_needed(chunk[0], fs, is_english)
            if n > 1:
                for part in split_long_verse(chunk[0], n, fs, is_english):
                    result.append((chunk_label, part, emphases))
                continue
        result.append((chunk_label, _join_verses(chunk), emphases))


def _extract_passages_grouped_impl(data, grouped_refs, book_map, *, allow_quote=False, font_size=None, is_english=False):
    """구절 그룹 추출 공통 구현."""
    result = []
    for ref_group in grouped_refs:
        for group in expand_ref_group(ref_group):
            for ref in group:
                if allow_quote and ref.startswith('<인용구>'):
                    result.append(('<인용구>\n', ref[5:], []))
                    continue
                _, emphases = parse_emphasis_from_ref(ref)
                for label, texts in _extract_ref(data, ref, book_map):
                    _chunk_and_append(result, label, texts, emphases, font_size=font_size, is_english=is_english)
    return result


def extract_passages_grouped(data, grouped_refs, font_size=None):
    """개역개정 구절 그룹 추출."""
    return _extract_passages_grouped_impl(data, grouped_refs, BOOK_ABBR_MAP_KOR, allow_quote=True, font_size=font_size, is_english=False)


def extract_passages_grouped_eng(data, grouped_refs, font_size=None):
    """ESV 구절 그룹 추출."""
    return _extract_passages_grouped_impl(data, grouped_refs, BOOK_ABBR_MAP_ENG, font_size=font_size, is_english=True)


def extract_passages_synchronized(kor_data, eng_data, grouped_refs, kor_font_size=26, eng_font_size=18):
    """
    한/영 구절을 동일한 절 경계로 동기화하여 추출.
    어느 한 쪽 언어라도 슬라이드 텍스트박스 높이를 초과하면 동일한 절에서 슬라이드를 분할한다.
    반환: (kor_entries, eng_entries)
    """
    if not kor_data and not eng_data:
        return [], []
    if not kor_data:
        return [], extract_passages_grouped_eng(eng_data, grouped_refs, font_size=eng_font_size)
    if not eng_data:
        return extract_passages_grouped(kor_data, grouped_refs, font_size=kor_font_size), []

    k_fs = kor_font_size if (kor_font_size and kor_font_size > 0) else 26
    e_fs = eng_font_size if (eng_font_size and eng_font_size > 0) else 18

    kor_result, eng_result = [], []

    for ref_group in grouped_refs:
        for group in expand_ref_group(ref_group):
            for ref in group:
                if ref.startswith('<인용구>'):
                    kor_result.append(('<인용구>\n', ref[5:], []))
                    eng_result.append(('', '', []))
                    continue

                _, emphases = parse_emphasis_from_ref(ref)
                k_items = _extract_ref(kor_data, ref, BOOK_ABBR_MAP_KOR)
                e_items = _extract_ref(eng_data, ref, BOOK_ABBR_MAP_ENG)

                num_items = max(len(k_items), len(e_items))
                for idx in range(num_items):
                    k_label, k_texts = k_items[idx] if idx < len(k_items) and k_items[idx] else ('', [])
                    e_label, e_texts = e_items[idx] if idx < len(e_items) and e_items[idx] else ('', [])

                    n_verses = max(len(k_texts), len(e_texts))
                    if n_verses == 0:
                        continue

                    # 실제 줄바꿈/수직 높이 기반 절 인덱스 분할 (공백 최소화 및 탄력적 고아 절 흡수)
                    k_list = [k_texts[i] if i < len(k_texts) else '' for i in range(n_verses)]
                    e_list = [e_texts[i] if i < len(e_texts) else '' for i in range(n_verses)]
                    chunks = partition_verses(k_list, e_list, kor_font_size=k_fs, eng_font_size=e_fs)

                    for chunk_indices in chunks:
                        k_chunk = [k_texts[i] for i in chunk_indices if i < len(k_texts)]
                        e_chunk = [e_texts[i] for i in chunk_indices if i < len(e_texts)]

                        if len(chunks) > 1:
                            actual_k_label = _rebuild_chunk_label(k_label, k_chunk) or k_label
                            actual_e_label = _rebuild_chunk_label(e_label, e_chunk) or e_label
                        else:
                            actual_k_label = k_label
                            actual_e_label = e_label

                        # 한 절만 있는데 어느 언어든 텍스트박스를 넘치면, 두 언어를 같은 장 수로 나눈다
                        if len(chunk_indices) == 1:
                            kt = k_chunk[0] if k_chunk else ''
                            et = e_chunk[0] if e_chunk else ''
                            n = max(verse_parts_needed(kt, k_fs, False), verse_parts_needed(et, e_fs, True))
                            if n > 1:
                                k_parts = split_long_verse(kt, n, k_fs, False)
                                e_parts = split_long_verse(et, n, e_fs, True)
                                for kp, ep in zip(k_parts, e_parts):
                                    kor_result.append((actual_k_label, kp, emphases))
                                    eng_result.append((actual_e_label, ep, emphases))
                                continue

                        kor_result.append((actual_k_label, _join_verses(k_chunk), emphases))
                        eng_result.append((actual_e_label, _join_verses(e_chunk), emphases))

    return kor_result, eng_result


# ─── 청킹 구절 주소 통합 헬퍼 ─────────────────────────────────────────────────
def should_unify_chunk(ref_group, n):
    """단일 ref + 세미콜론 없음 + 2개 이상 슬라이드로 분할된 경우 청킹으로 판단."""
    if n <= 1 or len(ref_group) != 1:
        return False
    clean = EMPHASIS_PATTERN.sub('', ref_group[0]).strip()
    return ';' not in clean and '\t' not in clean


def merge_labels(first_label, last_label):
    """
    '요한계시록 21:1-3' + '요한계시록 21:4' → '요한계시록 21:1-4'
    '창세기 1:1-31' + '창세기 2:1-3' → '창세기 1:1-2:3'
    """
    fl = first_label.strip()
    ll = last_label.strip()
    if fl == ll:
        return fl

    m1 = re.match(r'^(.*?)\s+(\d+):(\d+)(?:-(\d+)(?::(\d+))?)?$', fl)
    m2 = re.match(r'^(.*?)\s+(\d+):(\d+)(?:-(\d+)(?::(\d+))?)?$', ll)

    if m1 and m2 and m1.group(1) == m2.group(1):
        book = m1.group(1)
        ch1  = m1.group(2)
        v1   = m1.group(3)

        if m2.group(5):
            ch2 = m2.group(4)
            v2  = m2.group(5)
        elif m2.group(4):
            ch2 = m2.group(2)
            v2  = m2.group(4)
        else:
            ch2 = m2.group(2)
            v2  = m2.group(3)

        if ch1 == ch2:
            return f"{book} {ch1}:{v1}-{v2}"
        else:
            return f"{book} {ch1}:{v1}-{ch2}:{v2}"
    return fl


def extract_with_canonical_labels(kor_data, eng_data, grouped_refs, kor_font_size=None, eng_font_size=None):
    """
    grouped_refs를 순회하며 구절을 추출한다.
    단일 구절의 범위가 슬라이드 용량을 초과해 여러 장으로 청킹된 경우
    청크 슬라이드들의 주소 라벨을 원래의 전체 범위로 통일한다.
    """
    kor_entries, eng_entries = [], []

    for ref_group in grouped_refs:
        expanded_groups = expand_ref_group(ref_group)

        for single_group in expanded_groups:
            grp_kor, grp_eng = extract_passages_synchronized(
                kor_data, eng_data, [single_group],
                kor_font_size=kor_font_size or 26,
                eng_font_size=eng_font_size or 18
            )

            if not grp_kor and not grp_eng:
                # 조용히 빠뜨리지 않고 이유를 알려 준다 (미리보기에서 해당 항목이 오류로 표시됨)
                ref = single_group[0] if single_group else ''
                if kor_data:
                    raise ValueError(describe_missing_ref(kor_data, ref, BOOK_ABBR_MAP_KOR))
                if eng_data:
                    raise ValueError(describe_missing_ref(eng_data, ref, BOOK_ABBR_MAP_ENG))
                continue

            n = len(grp_kor) if grp_kor else len(grp_eng)

            if should_unify_chunk(single_group, n):
                if grp_kor:
                    canonical_kor = merge_labels(grp_kor[0][0], grp_kor[-1][0])
                    grp_kor = [(canonical_kor, v, e) for _, v, e in grp_kor]
                if grp_eng:
                    canonical_eng = merge_labels(grp_eng[0][0], grp_eng[-1][0])
                    grp_eng = [(canonical_eng, v, e) for _, v, e in grp_eng]
            elif len(single_group) == 1 and n == 1:
                if grp_kor:
                    grp_kor = [(lbl.strip(), v, e) for lbl, v, e in grp_kor]
                if grp_eng:
                    grp_eng = [(lbl.strip(), v, e) for lbl, v, e in grp_eng]

            kor_entries.extend(grp_kor)
            eng_entries.extend(grp_eng)

    return kor_entries, eng_entries
