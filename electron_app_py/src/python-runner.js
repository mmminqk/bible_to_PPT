'use strict';
/**
 * Python 브릿지 실행기
 *
 * generate_ppt.py를 상주 프로세스(--server)로 하나 띄워 두고, 요청을 한 줄씩 보내 결과를 받는다.
 * 성경 데이터와 python-pptx를 한 번만 불러오므로 미리보기와 변환이 빠르다.
 * 상주 프로세스를 띄울 수 없으면 예전처럼 요청마다 프로세스를 새로 띄운다.
 *
 * 사용할 Python을 고르는 순서:
 *   1) 앱에 내장된 런타임 (python-runtime/python.exe) — 배포판과 일반적인 개발 환경
 *   2) 시스템에 설치된 Python — 내장 런타임이 없을 때만 (macOS/Linux 개발 등)
 */

const path = require('path');
const fs   = require('fs');
const readline = require('readline');
const { spawn } = require('child_process');

const PREVIEW_TIMEOUT_MS = 60_000;
const GENERATE_TIMEOUT_MS = 180_000;  // 찬양 PPT를 여러 개 합칠 때를 생각해 넉넉히
const READY_TIMEOUT_MS = 30_000;
const STDERR_KEEP = 4000;

function timeoutFor(payload) {
  return payload && payload.action === 'preview' ? PREVIEW_TIMEOUT_MS : GENERATE_TIMEOUT_MS;
}

function timeoutResult(ms) {
  return {
    success: false,
    error: `Python 프로세스가 ${ms / 1000}초 내에 응답하지 않아 중단되었습니다. 다시 시도해 주세요.`,
  };
}

/**
 * @param {object} opts
 * @param {boolean} opts.isPackaged     app.isPackaged
 * @param {string}  opts.appDir         electron_app_py 폴더 (개발 환경)
 * @param {string}  opts.resourcesPath  process.resourcesPath (배포 환경)
 * @param {string}  [opts.rootPath]     text_DB·pptx_template·pptx_generator가 있는 폴더
 */
function createPythonRunner({ isPackaged, appDir, resourcesPath, rootPath = '' }) {
  const base       = isPackaged ? resourcesPath : appDir;
  const scriptPath = path.join(base, 'python', 'generate_ppt.py');
  const bundledExe = path.join(base, 'python-runtime', 'python.exe');

  /** 시도할 [실행 파일, 앞에 붙일 인자] 목록 */
  function candidates() {
    if (fs.existsSync(bundledExe)) return [[bundledExe, []]];
    if (isPackaged) return [];
    return process.platform === 'win32'
      ? [['py', ['-3']], ['python', []], ['python3', []]]
      : [['python3', []], ['python', []]];
  }

  function notFoundMessage() {
    if (isPackaged) {
      return '프로그램에 포함된 Python 실행 파일을 찾을 수 없습니다. 프로그램을 다시 설치해 주세요.\n'
        + `(${bundledExe})`;
    }
    return 'Python 실행 환경이 준비되지 않았습니다. '
      + 'start.bat을 다시 실행하거나, electron_app_py 폴더에서 "npm install"을 실행해 주세요.';
  }

  // ─── 한 번 실행 (상주 프로세스를 쓸 수 없을 때) ─────────────────────────────
  function runOnce(exe, prefixArgs, payload) {
    return new Promise((resolve) => {
      let settled = false;
      const finish = (value) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(value);
      };

      // -B: 설치 폴더에 __pycache__를 만들지 않는다
      const proc = spawn(exe, [...prefixArgs, '-B', scriptPath], {
        stdio: ['pipe', 'pipe', 'pipe'],
        windowsHide: true,
      });

      let stdout = '';
      let stderr = '';
      proc.stdout.setEncoding('utf8');
      proc.stderr.setEncoding('utf8');
      proc.stdout.on('data', d => { stdout += d; });
      proc.stderr.on('data', d => { stderr += d; });

      const ms = timeoutFor(payload);
      const timer = setTimeout(() => {
        proc.kill();
        finish({ result: timeoutResult(ms) });
      }, ms);

      // 실행 파일 자체를 찾지 못한 경우 → 다음 후보로
      proc.on('error', () => finish({ notFound: true }));

      proc.on('close', (code) => {
        try {
          finish({ result: JSON.parse(stdout.trim()) });
        } catch {
          // Windows의 Microsoft Store 가짜 python.exe 등: 출력 없이 9009로 끝난다
          if (code === 9009 && !stdout.trim()) return finish({ notFound: true });
          finish({ result: { success: false, error: stderr.trim() || `Python 종료 코드: ${code}` } });
        }
      });

      proc.stdin.on('error', () => {});  // 프로세스가 먼저 죽었을 때의 EPIPE 무시
      proc.stdin.end(JSON.stringify(payload));
    });
  }

  async function runOneShot(payload) {
    for (const [exe, prefixArgs] of candidates()) {
      const { result, notFound } = await runOnce(exe, prefixArgs, payload);
      if (!notFound) return result;
    }
    return { success: false, error: notFoundMessage() };
  }

  // ─── 상주 프로세스 ──────────────────────────────────────────────────────────
  let worker = null;          // 실행 중인 상주 프로세스
  let starting = null;        // 시작 중인 Promise
  let workerUnavailable = false;
  let disposed = false;

  /** 후보 하나로 상주 프로세스를 띄운다. 준비되면 worker 객체, 실패하면 null. */
  function spawnWorker(exe, prefixArgs) {
    return new Promise((resolve) => {
      const args = [...prefixArgs, '-B', scriptPath, '--server'];
      if (rootPath) args.push('--root', rootPath);
      let proc;
      try {
        proc = spawn(exe, args, { stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
      } catch {
        resolve(null);
        return;
      }

      const w = { proc, pending: new Map(), nextId: 1, stderr: '', ready: false };
      let settled = false;
      const settle = (value) => {
        if (settled) return;
        settled = true;
        clearTimeout(readyTimer);
        resolve(value);
      };
      const readyTimer = setTimeout(() => { proc.kill(); settle(null); }, READY_TIMEOUT_MS);

      proc.stderr.setEncoding('utf8');
      proc.stderr.on('data', d => { w.stderr = (w.stderr + d).slice(-STDERR_KEEP); });
      proc.stdin.on('error', () => {});
      proc.on('error', () => settle(null));

      const lines = readline.createInterface({ input: proc.stdout, crlfDelay: Infinity });
      lines.on('line', (line) => {
        let msg;
        try { msg = JSON.parse(line); } catch { return; }
        if (!w.ready) {
          if (msg && msg.ready) { w.ready = true; settle(w); }
          return;
        }
        const entry = w.pending.get(msg.id);
        if (!entry) return;
        w.pending.delete(msg.id);
        clearTimeout(entry.timer);
        entry.resolve(msg.result || { success: false, error: 'Python 응답이 비어 있습니다.' });
      });

      proc.on('exit', (code) => {
        settle(null);
        if (worker === w) worker = null;
        const reason = w.stderr.trim().split('\n').slice(-3).join('\n');
        for (const entry of w.pending.values()) {
          clearTimeout(entry.timer);
          entry.resolve({
            success: false,
            error: `Python 프로세스가 예기치 않게 종료되었습니다 (코드 ${code}). 다시 시도해 주세요.`
              + (reason ? `\n${reason}` : ''),
          });
        }
        w.pending.clear();
      });
    });
  }

  async function startWorker() {
    for (const [exe, prefixArgs] of candidates()) {
      const w = await spawnWorker(exe, prefixArgs);
      if (w) return w;
    }
    return null;
  }

  async function getWorker() {
    if (disposed || workerUnavailable) return null;
    if (worker) return worker;
    if (!starting) {
      starting = startWorker().then((w) => {
        starting = null;
        if (disposed && w) { w.proc.kill(); return null; }
        if (!w) workerUnavailable = true;  // 이후로는 한 번 실행 방식으로
        worker = w;
        return w;
      });
    }
    return starting;
  }

  function request(w, payload) {
    return new Promise((resolve) => {
      const id = w.nextId++;
      const ms = timeoutFor(payload);
      const timer = setTimeout(() => {
        w.pending.delete(id);
        // 멈춘 프로세스는 버리고, 다음 요청 때 새로 띄운다
        if (worker === w) worker = null;
        w.proc.kill();
        resolve(timeoutResult(ms));
      }, ms);
      w.pending.set(id, { resolve, timer });
      w.proc.stdin.write(JSON.stringify({ id, payload }) + '\n');
    });
  }

  /** @param {object} payload generate_ppt.py에 전달할 데이터 */
  async function run(payload) {
    const w = await getWorker();
    if (w) return request(w, payload);
    return runOneShot(payload);
  }

  /** 앱을 띄우자마자 상주 프로세스를 미리 준비한다 (첫 미리보기가 빨라진다). */
  function warmUp() {
    getWorker().catch(() => {});
  }

  function dispose() {
    disposed = true;
    if (worker) {
      worker.proc.stdin.end();
      worker.proc.kill();
      worker = null;
    }
  }

  return { run, warmUp, dispose };
}

module.exports = { createPythonRunner };
