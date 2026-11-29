// 세션 파일의 자리와 꼴 — 받는 손(edge_session.js)이 쓰고, Edge 줄(edge_cdp.js)이 그 파일이 적어 둔 Edge 의 포트를 읽는다. node 손들이 같은 자리 ·
// 같은 열쇠를 보게 하는 한 자리다. 파이썬 쪽은 ep_session.session_path 가 같은 차례(MAILBOX_COOKIES → places.json)로 따로 든다 — node 를 못 싣는다.
//
// 내는 것
//   sessionPath(arg) — 세션 파일의 절대 경로: 준 자리 → 환경변수 MAILBOX_COOKIES → places.json 의 기본 자리(앞의 ~ 는 홈). 파일이 있는지는 안 본다
//   sessionState(cookies, port) — 파일에 쓸 꼴 {cookies, origins, edgePort}. Playwright 저장 상태 꼴에 받은 Edge 의 포트 한 칸을 더한다 —
//     쿠키를 읽는 쪽(ep_session.load_jar · Playwright)은 모르는 칸을 안 본다
//   recordedPort(file) — 그 파일이 적어 둔 Edge 의 포트(숫자 글자) · 파일이 없거나 못 읽거나 칸이 없으면 null
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const { PLACES, env } = require('./ep_places.js');

const PORT_KEY = 'edgePort';         // 세션을 받은 Edge 의 디버깅 포트를 적는 칸 — 쓰는 손과 읽는 줄이 이 이름 하나를 본다
const PORT_FORM = /^\d+$/;           // 포트의 꼴 — 아니면 적힌 것이 없는 것으로 읽는다

// 세션 파일의 절대 경로 — 준 자리 → MAILBOX_COOKIES → places.json 의 기본 자리. 앞의 ~ 는 홈으로 연다
function sessionPath(arg) {
  const raw = arg || env('MAILBOX_COOKIES', PLACES.session_file);
  return path.resolve(raw.replace(/^~(?=$|[\\/])/, os.homedir()));
}

// 세션 파일에 쓸 꼴 — 쿠키 · 빈 사이트 저장소 · 그 쿠키를 받은 Edge 의 포트
const sessionState = (cookies, port) => ({ cookies, origins: [], [PORT_KEY]: String(port) });

// 세션 파일이 적어 둔 Edge 의 포트 — 없거나 못 읽거나 꼴이 아니면 null
function recordedPort(file) {
  try {
    const port = JSON.parse(fs.readFileSync(file, 'utf8'))[PORT_KEY];
    return PORT_FORM.test(String(port)) ? String(port) : null;
  } catch { return null; }
}

module.exports = { sessionPath, sessionState, recordedPort };
