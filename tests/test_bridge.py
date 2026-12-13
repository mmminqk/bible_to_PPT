"""
tests/test_bridge.py

electron_app_py/python/generate_ppt.py (Electron ↔ Python 브릿지) 테스트:
- 한 번 실행 / 상주 실행(--server) 모두 stdout에는 결과 JSON만 나가는지
- 미리보기가 항목별 오류를 돌려주는지
- 예배 통합 시 불러오지 못한 파일이 경고로 돌아오는지 (예전에는 stdout을 오염시켜 실패로 보였다)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SCRIPT = os.path.join(ROOT_DIR, 'electron_app_py', 'python', 'generate_ppt.py')
HAS_DATA = os.path.isdir(os.path.join(ROOT_DIR, 'text_DB', '개역개정-text'))


def _run_once(payload):
    proc = subprocess.run(
        [sys.executable, '-B', SCRIPT],
        input=json.dumps(payload).encode('utf-8'),
        capture_output=True, timeout=120,
    )
    stdout = proc.stdout.decode('utf-8').strip()
    return json.loads(stdout)  # stdout 전체가 JSON 하나여야 한다


@unittest.skipUnless(HAS_DATA, '성경 데이터가 없습니다')
class TestBridge(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_preview_reports_item_errors(self):
        result = _run_once({'action': 'preview', 'rootPath': ROOT_DIR, 'rawText': '1. 요 3:16\n2. 창 51:1'})
        self.assertTrue(result['success'])
        ok, bad = result['items']
        self.assertIsNone(ok['error'])
        self.assertEqual(ok['slides'][0]['main'][0], '요한복음 3:16')
        self.assertIn('50장까지', bad['error'])

    def test_generate_with_missing_slot_file_returns_warning(self):
        out = os.path.join(self.tmp.name, 'out.pptx')
        result = _run_once({
            'rootPath': ROOT_DIR, 'rawText': '1. 요 3:16', 'outputPath': out,
            'isIntegrated': True, 'worshipType': 'sunday',
            'slots': {'시작찬양': os.path.join(self.tmp.name, '없는파일.pptx')},
        })
        self.assertTrue(result['success'], result)
        self.assertEqual(len(result['warnings']), 1)
        self.assertTrue(os.path.isfile(out))

    def test_server_mode_protocol(self):
        proc = subprocess.Popen(
            [sys.executable, '-B', SCRIPT, '--server', '--root', ROOT_DIR],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(proc.kill)

        def read():
            return json.loads(proc.stdout.readline().decode('utf-8'))

        def send(i, payload):
            proc.stdin.write((json.dumps({'id': i, 'payload': payload}) + '\n').encode('utf-8'))
            proc.stdin.flush()

        self.assertEqual(read(), {'ready': True})
        send(1, {'action': 'preview', 'rootPath': ROOT_DIR, 'rawText': '1. 창 1:1'})
        send(2, {'action': 'preview', 'rootPath': ROOT_DIR, 'rawText': '1. 요 3:16'})
        out = os.path.join(self.tmp.name, 'server.pptx')
        send(3, {'rootPath': ROOT_DIR, 'rawText': '1. 요 3:16', 'outputPath': out})

        r1, r2, r3 = read(), read(), read()
        self.assertEqual((r1['id'], r2['id'], r3['id']), (1, 2, 3))
        self.assertEqual(r1['result']['items'][0]['slides'][0]['main'][0], '창세기 1:1')
        self.assertEqual(r2['result']['items'][0]['slides'][0]['main'][0], '요한복음 3:16')
        self.assertTrue(r3['result']['success'], r3)
        self.assertTrue(os.path.isfile(out))

        proc.stdin.close()
        self.assertEqual(proc.wait(timeout=30), 0)


if __name__ == '__main__':
    unittest.main()
