// 끝난 Teams 회의의 전사(.vtt) 글을 웹 Teams 화면 안에서 받는다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의 화면을 안 건드리고, 아무 탭도 안 누른다. 부르는 쪽은
// teams_web.py 의 transcript 하나다(어느 회의인가와 못 받은 까닭의 말은 teams_transcript.py 가 짓는다).
//
// 받는 것(표준 입력, JSON): url 웹 Teams 주소 · profile 두고 쓰는 프로필 폴더 · source 전사의 주소(기록 글의 amsTranscript — teams_calls.py 가 고른다)
// 내는 것(표준 출력, 한 줄에 JSON 하나): {edge: pid} · {open: true} · 끝에 {vtt} 받은 글, 또는 {why, status, login} 못 받았다 —
//   status 는 그 자리가 낸 HTTP 값(못 닿았으면 0), login 은 로그인을 묻는 화면에서 멈췄나
// ⚠ 쿠키로만 부른다 — 토큰을 따로 받아 Authorization 을 붙이면 거절된다
// 화면에서 잰 것은 references/SOURCES.md 「회의 — 옵션 화면과 통화 글」 이 든다.
'use strict';
const { ready, session, finish } = require('./teams_web_page.js');

const TOTAL_SECONDS = 150;         // 한 판의 위 — teams_web.py 의 시한보다 짧아 Edge 를 제 손으로 닫고 끝난다
const ANSWER_MS = 12000;           // 부름 하나의 답 — Edge 의 답을 기다리는 시한(edge_cdp.js)보다 짧다

// 화면 안에서 도는 것
async function take(_, url, ms) {
  try {
    const r = await fetch(url, { credentials: 'include', signal: AbortSignal.timeout(ms) });
    return { status: r.status, text: r.ok ? await r.text() : '' };
  } catch (e) { return { status: 0, text: '', why: e.message }; }
}

async function work(page, job) {
  await ready(page);
  const got = await page.run(take, job.source, ANSWER_MS);
  if (got.status === 200) return { vtt: got.text };
  return { status: got.status, login: false, why: got.status ? `전사 자리가 거절했다(${got.status})` : `전사 자리에 못 닿았다(${got.why || '답이 없다'})` };
}

finish(session(TOTAL_SECONDS, () => ({}), work), e => ({ status: 0, login: !!e.login, why: e.message }));
