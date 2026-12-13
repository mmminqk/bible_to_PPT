#!/usr/bin/env python3
"""
Electron → Python IPC 브릿지 스크립트

두 가지 방식으로 실행된다.

1) 한 번 실행 (기본)
   stdin:  JSON 요청 하나
   stdout: JSON 결과 하나

2) 상주 실행 (--server [--root 경로])
   앱이 켜져 있는 동안 프로세스 하나를 계속 띄워 두고 요청을 한 줄씩 주고받는다.
   성경 데이터와 python-pptx를 한 번만 불러오므로 미리보기·변환이 빠르다.
   시작:   {"ready": true}
   요청:   {"id": 1, "payload": {...}}       (한 줄)
   응답:   {"id": 1, "result": {...}}        (한 줄)

요청(payload):
   { action?: 'preview' | 'scanTemplate', rawText, style, boldFont, outputPath, rootPath,
     isIntegrated?, worshipType?, slots?, languages?, customTemplatePath?, templatePath? }
결과:
   { success: bool, error?: str, code?: str, detail?: str, warnings?: [str], items?: [...], slots?: [...] }

stdout에는 결과 JSON만 나가야 한다. 처리 중 다른 코드가 print()한 내용은 stderr로 돌린다.
"""

import contextlib
import json
import os
import sys
import threading
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))  # 개발 환경: electron_app_py/python/ -> ../../

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

_RESULT_OUT = sys.stdout  # 결과 전용. 처리 중에는 sys.stdout을 stderr로 바꿔 둔다.


# ─── 경로 / 모듈 ──────────────────────────────────────────────────────────────
def _use_root(root_from_electron):
    """프로젝트 루트를 정하고 pptx_generator 패키지를 불러올 수 있게 한다."""
    root = root_from_electron if root_from_electron and os.path.isdir(root_from_electron) else DEFAULT_ROOT
    if root not in sys.path:
        sys.path.insert(0, root)
    return root


def _core():
    """python-pptx 없이 쓸 수 있는 모듈 (미리보기용)."""
    from pptx_generator import constants, parser, loader
    return constants, parser, loader


def _paths(root):
    return {
        'kor_dir':  os.path.join(root, 'text_DB', '개역개정-text'),
        'esv_file': os.path.join(root, 'text_DB', 'ESV-text', 'ESV_cleaned.txt'),
        'template': os.path.join(root, 'pptx_template', 'template.pptx'),
        'sunday':   os.path.join(root, 'pptx_template', 'sunday_template.pptx'),
        'wednesday': os.path.join(root, 'pptx_template', 'wednesday_template.pptx'),
    }


# ─── 성경 데이터 (상주 실행 중에는 메모리에 보관) ───────────────────────────────
_BIBLE_CACHE = {}
_BIBLE_LOCK = threading.Lock()


def _source_signature(path):
    """원문 파일이 바뀌었는지 알아보기 위한 값 (폴더면 안의 .txt 파일들의 수정 시각)."""
    if os.path.isdir(path):
        return tuple(
            (f, os.path.getmtime(os.path.join(path, f)))
            for f in sorted(os.listdir(path)) if f.endswith('.txt')
        )
    return os.path.getmtime(path)


def _cached_bible(kind, path, load):
    signature = _source_signature(path)
    with _BIBLE_LOCK:
        hit = _BIBLE_CACHE.get((kind, path))
        if hit and hit[0] == signature:
            return hit[1]
        data = load()
        _BIBLE_CACHE[(kind, path)] = (signature, data)
        return data


def _load_bible_data(root, inc_kor, inc_eng, required=False):
    constants, _, loader = _core()
    p = _paths(root)
    kor_data = eng_data = None
    if inc_kor:
        if os.path.isdir(p['kor_dir']):
            kor_data = _cached_bible('kor', p['kor_dir'], lambda: loader.load_kor_bible(p['kor_dir'], constants.BIBLE_BOOKS))
        elif required:
            raise FileNotFoundError(f"한글 성경 폴더 없음: {p['kor_dir']}")
    if inc_eng:
        if os.path.isfile(p['esv_file']):
            eng_data = _cached_bible('esv', p['esv_file'], lambda: loader.parse_scripture_file(p['esv_file']))
        elif required:
            raise FileNotFoundError(f"ESV 파일 없음: {p['esv_file']}")
    return kor_data, eng_data


def _languages(data):
    languages = data.get('languages') or {'kor': True, 'eng': True}
    return bool(languages.get('kor', True)), bool(languages.get('eng', True))


# ─── 항목 → 슬라이드 데이터 ───────────────────────────────────────────────────
def item_entries(kind, content, kor_data, eng_data, inc_kor, inc_eng, style):
    """항목 하나를 (main_entries, sub_entries)로 변환한다. 변환과 미리보기가 같은 경로를 쓴다."""
    _, parser, loader = _core()
    main, sub = [], []
    if kind == 'responsive':
        resp_title, resp_slides = parser.parse_responsive_item(content)
        for st in resp_slides:
            main.append((resp_title, st, []))
            sub.append(('', '', []))

    elif kind == 'quote':
        q_title, clean_body, q_emphases = parser.parse_quote_content(content)
        main.append((q_title, clean_body, q_emphases))
        sub.append(('', '', []))

    else:  # 'verse'
        grouped_refs = parser.parse_multi_refs_line(content)
        if not grouped_refs:
            return main, sub

        k, e = loader.extract_with_canonical_labels(
            kor_data, eng_data, grouped_refs,
            kor_font_size=style.get('kor_body', {}).get('size', 28),
            eng_font_size=style.get('eng_body', {}).get('size', 18),
        )

        if inc_kor and inc_eng:
            main.extend(k)
            sub.extend(e)
        elif inc_kor:
            main.extend(k)
            sub.extend([('', '', []) for _ in k])
        else:
            main.extend(e)
            sub.extend([('', '', []) for _ in e])
    return main, sub


def build_scripture_presentation(raw_text, kor_data, eng_data, inc_kor, inc_eng, style, bold_font, bible_tmpl, is_integrated):
    """사용자 입력 raw_text를 바탕으로 Presentation 객체를 생성한다."""
    _, parser, _ = _core()
    from pptx_generator import generator

    main_entries, sub_entries, group_sizes = [], [], []
    for kind, content in parser.split_items(raw_text):
        m, s = item_entries(kind, content, kor_data, eng_data, inc_kor, inc_eng, style)
        main_entries.extend(m)
        sub_entries.extend(s)
        if m:
            group_sizes.append(len(m))

    if not main_entries:
        return None

    scripture_prs = generator.add_scripture_to_ppt(
        template_path=bible_tmpl,
        verse_texts=main_entries,
        verse_texts_eng=sub_entries,
        style=style,
        bold_font=bold_font,
        return_prs=True,
    )

    if group_sizes and not is_integrated:
        generator.insert_black_slides(scripture_prs, group_sizes)

    return scripture_prs


# ─── 동작별 처리 ──────────────────────────────────────────────────────────────
def scan_template(data, root):
    from pptx_generator import pptx_merger as pm
    template_path = (data.get('templatePath') or '').strip()
    if not template_path or not os.path.isfile(template_path):
        return {'success': False, 'error': f'템플릿 파일을 찾을 수 없습니다: {template_path}'}
    found_tags, seen = [], set()
    for slot in pm.scan_template_slots(template_path):
        for t in slot.get('tags', []):
            t_clean = t.strip()
            if t_clean not in seen:
                seen.add(t_clean)
                found_tags.append({
                    'tag': f'{{{{{t_clean}}}}}',
                    'name': t_clean,
                    'type': 'scripture' if pm.is_scripture_tag(t_clean) else 'file',
                })
    return {'success': True, 'slots': found_tags}


def preview(data, root):
    constants, parser, _ = _core()
    style = constants.get_full_style(data.get('style'))
    inc_kor, inc_eng = _languages(data)
    kor_data, eng_data = _load_bible_data(root, inc_kor, inc_eng)

    items = []
    for kind, content in parser.split_items(data.get('rawText', '')):
        out = {'kind': kind, 'slides': [], 'error': None}
        try:
            m, s = item_entries(kind, content, kor_data, eng_data, inc_kor, inc_eng, style)
            out['slides'] = [
                {'main': [m[i][0], m[i][1], m[i][2]],
                 'sub':  [s[i][0], s[i][1], s[i][2]] if i < len(s) else ['', '', []]}
                for i in range(len(m))
            ]
        except Exception as e:
            out['error'] = str(e)
        items.append(out)
    return {'success': True, 'items': items}


def generate(data, root):
    constants, _, _ = _core()
    raw_text      = (data.get('rawText') or '').strip()
    style         = constants.get_full_style(data.get('style'))
    bold_font     = data.get('boldFont') or constants.DEFAULT_BOLD_FONT
    output_path   = data['outputPath']
    inc_kor, inc_eng = _languages(data)
    is_integrated = bool(data.get('isIntegrated', False))
    worship_type  = data.get('worshipType', 'sunday')
    warnings = []

    if not inc_kor and not inc_eng:
        raise ValueError('최소 하나의 언어를 선택해야 합니다.')

    p = _paths(root)
    if not os.path.isfile(p['template']):
        raise FileNotFoundError(f"성경 기본 템플릿 없음: {p['template']}")

    kor_data, eng_data = _load_bible_data(root, inc_kor, inc_eng, required=True)

    scripture_prs = None
    if raw_text:
        scripture_prs = build_scripture_presentation(
            raw_text=raw_text,
            kor_data=kor_data,
            eng_data=eng_data,
            inc_kor=inc_kor,
            inc_eng=inc_eng,
            style=style,
            bold_font=bold_font,
            bible_tmpl=p['template'],
            is_integrated=is_integrated,
        )

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    if is_integrated:
        from pptx_generator import pptx_merger as pm
        if worship_type == 'wednesday':
            worship_tmpl_path = p['wednesday']
        elif worship_type == 'custom':
            worship_tmpl_path = data.get('customTemplatePath') or ''
        else:
            worship_tmpl_path = p['sunday']

        if not os.path.isfile(worship_tmpl_path):
            raise FileNotFoundError(f'예배 템플릿 파일 없음: {worship_tmpl_path}')

        pm.merge_worship_ppt(
            template_path=worship_tmpl_path,
            scripture_prs=scripture_prs,
            external_slots=data.get('slots') or {},
            output_path=output_path,
            warnings=warnings,
        )
    else:
        if not scripture_prs:
            raise ValueError(
                '슬라이드를 생성할 수 없습니다. '
                '유효한 성경 구절 또는 <교독문> / <인용> 항목을 입력하세요.'
            )
        scripture_prs.save(output_path)

    return {'success': True, 'warnings': warnings}


_ACTIONS = {
    'scanTemplate': scan_template,
    'preview': preview,
}


def handle(data):
    """요청 하나를 처리해 결과 dict를 돌려준다. 예외는 결과로 바꾼다."""
    try:
        with contextlib.redirect_stdout(sys.stderr):
            root = _use_root((data or {}).get('rootPath', ''))
            action = _ACTIONS.get(data.get('action'), generate)
            return action(data, root)
    except PermissionError as e:
        target = getattr(e, 'filename', '') or ''
        name = os.path.basename(str(target)) if target else '파일'
        return {
            'success': False,
            'code': 'file_locked',
            'error': f"'{name}'에 저장할 수 없습니다. PowerPoint 등에서 열려 있다면 닫고 다시 시도해 주세요.",
            'detail': traceback.format_exc(),
        }
    except Exception as e:
        return {'success': False, 'error': str(e) or type(e).__name__, 'detail': traceback.format_exc()}


def _emit(obj):
    _RESULT_OUT.write(json.dumps(obj, ensure_ascii=False) + '\n')
    _RESULT_OUT.flush()


# ─── 실행 방식 ────────────────────────────────────────────────────────────────
def _warm_up(root):
    """상주 실행 시작 직후: 무거운 모듈과 성경 데이터를 미리 불러 둔다 (실패해도 무시)."""
    try:
        _load_bible_data(_use_root(root), True, True)
        from pptx_generator import generator, pptx_merger  # noqa: F401
    except Exception:
        traceback.print_exc(file=sys.stderr)


def serve(root):
    stdin = sys.stdin.buffer
    # 상주 실행 중에는 결과를 _RESULT_OUT으로만 보내고, 다른 출력은 모두 stderr로 간다.
    # (요청마다 바꾸면 미리 불러오기 스레드와 겹칠 때 원래 stdout으로 되돌아갈 수 있다)
    sys.stdout = sys.stderr
    _emit({'ready': True})
    threading.Thread(target=_warm_up, args=(root,), daemon=True).start()
    for raw_line in stdin:
        line = raw_line.decode('utf-8').strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as e:
            _emit({'id': None, 'result': {'success': False, 'error': f'JSON 파싱 실패: {e}'}})
            continue
        _emit({'id': message.get('id'), 'result': handle(message.get('payload') or {})})


def run_once():
    raw_input = sys.stdin.buffer.read().decode('utf-8').strip()
    try:
        data = json.loads(raw_input)
    except json.JSONDecodeError as e:
        _emit({'success': False, 'error': f'JSON 파싱 실패: {e}'})
        return 1
    result = handle(data)
    _emit(result)
    return 0 if result.get('success') else 1


if __name__ == '__main__':
    if '--server' in sys.argv:
        root_arg = ''
        if '--root' in sys.argv:
            i = sys.argv.index('--root')
            root_arg = sys.argv[i + 1] if i + 1 < len(sys.argv) else ''
        serve(root_arg)
    else:
        sys.exit(run_once())
