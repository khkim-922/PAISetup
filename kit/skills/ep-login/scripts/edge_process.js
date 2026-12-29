// Edge 를 어디서 찾고 어떤 깃발로 띄우며 어느 포트를 먼저 보나를 정한다 — 포트가 열리기를 몇 초 기다리나, 세션이 사는 Edge 를 어떻게 가리나, 탭 목록 · 새 탭 · 탭 닫기가 여기 있고, 열린 화면 안에서 주고받는 말은 `edge_cdp.js` 가
// 든다. 입구(ep_login.js)와 받는 손(edge_session.js)이 같은 차례로 본다. Edge 줄(edge_cdp.js)은 사내 세션이 사는 Edge 의 포트(sessionPort)를 여기서 받는다.
//
// 내는 것
//   findEdge() — msedge.exe 의 경로 · 못 찾으면 ""
//   version(port) — 그 포트의 /json/version 답 · 없으면 null
//   scanPorts() — 이 PC 에서 디버깅 포트를 연 Edge 의 포트 · 못 읽었으면 null
//   debugPorts(cfg, found) — 볼 포트: 입구의 포트가 먼저, 그 뒤 찾은 포트(found — 안 주면 지금 찾는다)
//   portsToSee(cfg) — 볼 포트의 차례: EDGE_DEBUG_PORT 를 줬으면 그것, 아니면 debugPorts
//   openPort(cfg) — 그 차례에서 처음 답하는 포트 · 없으면 null
//   sessionPort(cfg, recorded) — 사내 세션이 사는 Edge 의 포트: 세션 파일이 적어 둔 포트(recorded)가 볼 포트 안이고 아직 답하면 그것, 아니면 입구의 포트
//   tabList(port) — 디버깅 포트의 탭 목록 · 그 포트에 창이 없으면(연결 거절) [] · 못 읽었으면(시한 · 그 밖의 오류) null
//   newTab(port, url) · closeTarget(port, id) — 디버깅 포트에 새 탭 · 탭 닫기
//   startEdge(exe, dir, port) — 그 프로필의 Edge 창 하나를 그 포트와 빈 탭(BLANK)으로 띄운다 · 띄운 pid
//   waitPort(port) — 띄운 Edge 의 포트가 PORT_MS 안에 열리면 그 Edge 의 이름(Browser) · 안 열렸으면 ''
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync, spawn } = require('child_process');

const VERSION_MS = 2000;             // 디버깅 포트의 /json/version 답 시한 — 포트가 없으면 곧 끊긴다
const TAB_LIST_MS = 10000;           // 탭 목록(/json/list) 답 하나의 시한 — 창이 없는 포트는 연결 거절로 이보다 일찍 끝나니(윈도는 닫힌 포트의
                                     // 거절에도 1~2초를 쓸 수 있다) 이 시한을 다 쓰는 것은 창이 떠 있는데 바쁜 판뿐이다. 그 판을 「탭이 없다」로 접으면
                                     // 돌려주기가 닫을 탭을 0 으로 센다 — 바쁜 PC 의 산 창이 답하기에 넉넉하게 두고, 넘으면 「못 읽었다」로 낸다
const EDGE_BROWSER = /^Edg\//;       // /json/version 의 Browser 가 Edge 인 꼴 — 적힌 포트를 그 사이 다른 Chromium 이 쥐었으면 그 포트를 안 쓴다
const PORT_MS = 15000;               // 띄운 뒤 포트가 열리기를 기다리는 시한
const PORT_POLL_MS = 500;             // 띄운 Edge 의 포트가 열렸나 다시 보는 사이(ms)
const BLANK = 'about:blank';         // 띄운 창의 첫 탭 — 열 주소는 붙은 뒤에 연다(로그인 탭 · 쿠키를 먼저 넣는 창)
const FIND_MS = 5000;                // 디버깅 포트를 연 Edge 찾기(debugPorts 의 PowerShell 한 번)의 시한
const CANDIDATES = [                 // Edge 가 깔리는 자리 — 시스템 설치(32 · 64 비트)가 먼저, 사용자 설치가 끝
  [process.env['ProgramFiles(x86)'], 'Microsoft', 'Edge', 'Application', 'msedge.exe'],
  [process.env.ProgramFiles, 'Microsoft', 'Edge', 'Application', 'msedge.exe'],
  [process.env.LOCALAPPDATA, 'Microsoft', 'Edge', 'Application', 'msedge.exe'],
];

// 깔린 Edge 의 경로 — CANDIDATES 의 차례로 처음 있는 것
function findEdge() {
  for (const parts of CANDIDATES) {
    if (!parts[0]) continue;
    const exe = path.join(...parts);
    if (fs.existsSync(exe)) return exe;
  }
  return '';
}

// 디버깅 포트 하나에 /json/version 을 묻는다
async function version(port) {
  return fetch(`http://127.0.0.1:${port}/json/version`, { signal: AbortSignal.timeout(VERSION_MS) })
    .then(r => r.json()).catch(() => null);
}

// 그 포트에 창이 없다는 답인가 — 연결 거절(아무도 안 듣는다)과, fetch 가 아예 안 붙는 막힌 포트(명세의 bad port — 검사는 9 를 「아무도 안 듣는
// 포트」로 쓴다 · 어느 손도 그 포트의 창을 못 본다)뿐이다. 시한 · 끊김 · 꼴 아닌 답은 창이 있을 수 있어 여기 안 든다
const noWindow = error => {
  const cause = (error && error.cause) || {};
  return cause.code === 'ECONNREFUSED' || cause.message === 'bad port';
};

// 디버깅 포트의 탭 목록(/json/list) — 내는 것: 탭의 배열 · 그 포트에 창이 없으면 [] · 못 읽었으면 null(시한 · 끊김 · 꼴 아닌 답 — 창이 있을 수
// 있다). 둘을 가르는 까닭: 못 읽은 것을 빈 목록으로 접으면 부르는 쪽이 「닫을 탭이 없다」로 세어 거짓 0 을 낸다
async function tabList(port) {
  try {
    const got = await fetch(`http://127.0.0.1:${port}/json/list`, { signal: AbortSignal.timeout(TAB_LIST_MS) }).then(r => r.json());
    return Array.isArray(got) ? got : null;
  } catch (error) {
    return noWindow(error) ? [] : null;
  }
}

// 디버깅 포트에 새 탭 하나를 그 주소로 연다(/json/new) — 내는 것: 그 탭 · 못 열었으면 null
const newTab = (port, url) => fetch(`http://127.0.0.1:${port}/json/new?${url}`, { method: 'PUT' }).then(r => r.json()).catch(() => null);

// 디버깅 포트로 탭 하나를 닫는다(/json/close) — 내는 것: 닫았나
const closeTarget = (port, id) => fetch(`http://127.0.0.1:${port}/json/close/${id}`).then(r => r.ok).catch(() => false);

// 이 PC 에서 디버깅 포트를 연 Edge 의 포트를 찾는다 — 브라우저 프로세스(--type= 없는 것)의 명령줄에서 읽는다(포트는 그 Edge 가 처음 뜰
// 때의 플래그라 명령줄이 원본이다). 내는 것: 찾은 포트 · 못 읽었으면(윈도가 아니다 · 시한 · PowerShell 이 졌다) null
function scanPorts() {
  if (process.platform !== 'win32') return null;
  try {
    const out = execFileSync('powershell', ['-NoProfile', '-Command',
      "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -notmatch '--type=' } | " +
      'ForEach-Object { $_.CommandLine }'], { encoding: 'utf8', timeout: FIND_MS, windowsHide: true });
    return [...out.matchAll(/--remote-debugging-port=(\d+)/g)].map(m => m[1]);
  } catch { return null; }
}

// 볼 포트 — 입구의 포트가 먼저, 나머지는 찾은 차례(found — 안 주면 지금 찾는다). 못 찾았으면 입구의 포트만
const debugPorts = (cfg, found = scanPorts()) => [...new Set([cfg.port, ...(found || [])])];

// 볼 포트의 차례 — 준 포트(EDGE_DEBUG_PORT)가 있으면 그것만, 없으면 이 PC 에서 찾는다
const portsToSee = cfg => cfg.ports || debugPorts(cfg);

// 포트를 연 Edge 가운데 받는 손이 먼저 붙는 것 — 그 손과 같은 차례로 처음 답하는 포트
async function openPort(cfg) {
  for (const port of portsToSee(cfg)) if (await version(port)) return port;
  return null;
}

// 사내 세션이 사는 Edge 의 포트 — 세션 파일이 적어 둔 포트(recorded — 받는 손이 세션을 거둔 Edge)가 볼 포트 안이고 아직 답하면 그 포트, 아니면
// 입구의 포트(cfg.port). 답한 것이 Edge 가 아니면(그 포트를 다른 Chromium 이 쥐었다) 입구의 포트다. 볼 포트의 울타리는 받는 손과 같다
// (EDGE_DEBUG_PORT 를 주면 그 안만). 까닭은 references/DESIGN.md 「사람에게 창을 띄우는 자리」. 프로세스를 안 띄우고, 적힌 포트가 입구의 포트와
// 다를 때만 그 포트에 /json/version 을 한 번 묻는다
async function sessionPort(cfg, recorded) {
  if (!recorded || recorded === cfg.port || (cfg.ports && !cfg.ports.includes(recorded))) return cfg.port;
  const answer = await version(recorded);
  return answer && EDGE_BROWSER.test(answer.Browser || '') ? recorded : cfg.port;
}

// 그 프로필의 Edge 를 포트와 빈 탭으로 띄운다 — 내는 것: 띄운 프로세스의 pid. 떼어 띄운다(부른 쪽이 끝나도 창은 산다).
// ``windowless`` 면 창 없이 띄운다 — 붙은 손이 제 창을 따로 여는 판(빌려 주기)에 빈 창이 하나 더 남지 않게. 로그인 입구는 그 빈 탭을 로그인 탭으로 쓴다.
// 동기화는 끈다(--disable-sync) — 새 프로필은 윈도 계정으로 저절로 로그인해 동기화를 묻는 작은 창을 따로 띄우고, 동기화된 확장이 안내 탭을
// 앞으로 내면 로그인 탭에 뜬 「EP 접속 정보」 창이 닫힌다(SOURCES 「잰 것」). 이 창은 사람의 즐겨찾기 · 확장을 안 들인다
function startEdge(exe, dir, port, { windowless = false } = {}) {
  const args = [`--remote-debugging-port=${port}`, '--remote-debugging-address=127.0.0.1', `--user-data-dir=${dir}`,
    '--no-first-run', '--no-default-browser-check', '--disable-sync', windowless ? '--no-startup-window' : BLANK];
  const child = spawn(exe, args, { detached: true, stdio: 'ignore', windowsHide: false });
  child.unref();
  return child.pid;
}

// 띄운 Edge 의 포트가 열리기를 PORT_MS 까지 본다 — 내는 것: 그 Edge 의 이름(Browser) · 안 열렸으면 ''
async function waitPort(port) {
  const deadline = Date.now() + PORT_MS;
  while (Date.now() < deadline) {
    await new Promise(r => setTimeout(r, PORT_POLL_MS));
    const v = await version(port);
    if (v && v.Browser) return v.Browser;
  }
  return '';
}

module.exports = { VERSION_MS, BLANK, findEdge, version, tabList, newTab, closeTarget, scanPorts, debugPorts, portsToSee, openPort, sessionPort, startEdge, waitPort };
