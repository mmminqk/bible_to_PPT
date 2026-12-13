"""
성경 원문 데이터(text_DB) 무결성 검사.

원문 파일을 고치거나 새로 바꿨을 때 다음 문제가 다시 생기지 않았는지 확인한다.
- 책·장·절 누락, 다음 절이 앞 절 줄 끝에 붙은 경우 (예: '...suffering2Th 1:6 since')
- 옛 인코딩 변환 중 '?'로 바뀐 한글 음절, NUL 문자, 본문에 섞인 각주 번호 ('재판1)하리니')
- 개역개정과 ESV의 장별 절 수 불일치

실행: python -m unittest discover -s tests -p "test_data.py"
"""
import os
import re
import sys
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from pptx_generator.constants import BIBLE_BOOKS
from pptx_generator.loader import extract_with_canonical_labels, load_kor_bible, parse_scripture_file
from pptx_generator.parser import BOOK_ABBR_MAP_KOR, BOOK_DB_KEY_MAP_ENG

KOR_DIR = os.path.join(ROOT_DIR, 'text_DB', '개역개정-text')
ESV_FILE = os.path.join(ROOT_DIR, 'text_DB', 'ESV-text', 'ESV_cleaned.txt')

# 정경 66권의 장 수 (합계 1,189장)
CHAPTER_COUNTS = [
    50, 40, 27, 36, 34, 24, 21, 4, 31, 24, 22, 25, 29, 36, 10, 13, 10, 42, 150, 31, 12, 8, 66, 52, 5, 48,
    12, 14, 3, 9, 1, 4, 7, 3, 3, 3, 2, 14, 4,
    28, 16, 24, 21, 28, 16, 16, 13, 6, 6, 4, 4, 5, 3, 6, 4, 3, 1, 13, 5, 5, 3, 5, 1, 1, 1, 22,
]
ESV_KEYS = [BOOK_DB_KEY_MAP_ENG[abbr] for abbr in BOOK_ABBR_MAP_KOR]


def _kor_lines():
    for name in sorted(os.listdir(KOR_DIR)):
        if name.endswith('.txt'):
            with open(os.path.join(KOR_DIR, name), encoding='utf-8') as f:
                for line in f:
                    yield name, line.rstrip('\r\n')


def _esv_lines():
    with open(ESV_FILE, encoding='utf-8') as f:
        for line in f:
            yield line.rstrip('\r\n')


@unittest.skipUnless(os.path.isdir(KOR_DIR) and os.path.isfile(ESV_FILE), '성경 원문 파일 없음')
class TestBibleTextFiles(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.kor = load_kor_bible(KOR_DIR, BIBLE_BOOKS)
        cls.eng = parse_scripture_file(ESV_FILE)

    def test_every_book_and_chapter_present(self):
        self.assertEqual(sum(CHAPTER_COUNTS), 1189)
        for book, key, n in zip(BIBLE_BOOKS, ESV_KEYS, CHAPTER_COUNTS):
            self.assertEqual(len(self.kor[book]), n, book)
            self.assertEqual(len(self.eng[key]), n, key)

    def test_verse_counts_match_between_translations(self):
        for book, key in zip(BIBLE_BOOKS, ESV_KEYS):
            for ci, (k, e) in enumerate(zip(self.kor[book], self.eng[key])):
                self.assertEqual(len(k), len(e), f'{book} {ci + 1}장')

    def test_no_verse_numbers_skipped_in_source(self):
        """원문 파일에 줄 자체가 없는 절이 없어야 한다 (파서는 빈 칸으로 채우므로 원문을 직접 본다)."""
        seen = {}
        pattern = re.compile(r'^([1-3]?[A-Za-z]+) (\d+):(\d+)')
        for line in _esv_lines():
            m = pattern.match(line)
            if m:
                seen.setdefault((m.group(1), int(m.group(2))), set()).add(int(m.group(3)))
        for (book, chap), verses in seen.items():
            missing = sorted(set(range(1, max(verses) + 1)) - verses)
            self.assertFalse(missing, f'ESV {book} {chap}:{missing}')

    def test_no_verse_glued_to_previous_line(self):
        glued = re.compile(r'[a-z,;.]([1-3]?[A-Z][a-z]{1,2}) \d+:\d+ ')
        for line in _esv_lines():
            self.assertIsNone(glued.search(line), line[:60])

    def test_esv_space_after_punctuation(self):
        for line in _esv_lines():
            self.assertIsNone(re.search(r'[a-z][?!;:,.][A-Za-z]', line), line[:60])

    def test_korean_text_has_no_conversion_damage(self):
        for name, line in _kor_lines():
            ref = line.split(' ', 1)[0]
            self.assertNotIn('?', line, f'{name} {ref}: 깨진 음절')
            self.assertNotIn('\x00', line, f'{name} {ref}: NUL 문자')
            self.assertIsNone(re.search(r'[가-힣]\d+\)', line), f'{name} {ref}: 각주 번호')
            self.assertNotIn('  ', line, f'{name} {ref}: 연속 공백')

    def test_restored_syllables(self):
        self.assertIn('아스마웻', self.kor['사무엘하'][22][30])
        self.assertIn('훕빔', self.kor['창세기'][45][20])
        self.assertIn('쁄라', self.kor['이사야'][61][3])

    def test_esv_versification_follows_korean_in_2_corinthians_13(self):
        _, e = extract_with_canonical_labels(self.kor, self.eng, [['고후 13:13']], 28, 20)
        self.assertTrue(e[0][1].startswith('13 The grace of the Lord Jesus Christ'))
        _, e = extract_with_canonical_labels(self.kor, self.eng, [['고후 13:11']], 28, 20)
        self.assertIn('Greet one another with a holy kiss.', e[0][1])
        self.assertEqual(self.eng['2Co'][12][13], '')

    def test_previously_glued_verses_are_separate(self):
        self.assertTrue(self.eng['2Th'][0][5].startswith('6 since indeed God'))
        self.assertTrue(self.eng['2Pe'][1][7].startswith('8 (for as that righteous man'))
        self.assertNotIn('2Th', self.eng['2Th'][0][4])
        self.assertNotIn('2Pe', self.eng['2Pe'][1][6])


if __name__ == '__main__':
    unittest.main()
