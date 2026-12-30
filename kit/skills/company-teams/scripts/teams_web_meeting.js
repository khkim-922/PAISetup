// 웹 Teams 의 「새 모임」 창을 회의 경로로 열어, 채워진 칸이 부른 쪽이 본 판과 같을 때만 보내기를 누른다 — 두고 쓰는 프로필의 Edge 를 접어 띄워
// 사람의 Edge · 앞 창 · 키보드를 안 건드린다. 부르는 쪽은 teams_web.py 의 send_meeting 하나다(사람의 확인 열쇠는 스킬 company-calendar 가 앞에서 잰다).
// ⚠ 회의 주소(/l/meeting/new)로 바로 가지 않는다 — 그 주소의 안내 화면이 데스크톱 Teams 를 불러 사람 화면에 같은 창을 띄운다. 웹 Teams 가
// 다 선 뒤 화면 안에서 경로를 바꾼다(로그인을 거치는 사이에는 경로가 떨어진다).
//
// 받는 것(표준 입력, JSON): url 웹 Teams 주소 · route 회의 경로(#/l/meeting/new?…) · profile 두고 쓰는 프로필 폴더 ·
//   expect {title, times: [시작 날, 시작 시각, 끝 날, 끝 시각] 창이 적는 꼴 그대로, people 참석자 수, note 설명의 글자(없으면 빈 글)}
// 내는 것(표준 출력, 한 줄에 JSON 하나): {edge: pid} 띄운 Edge · {step: "clicking"} 보내기를 누르기 직전 ·
//   끝에 {sent: true | false | null, why}. false 는 보내기를 안 눌렀다, null 은 눌렀는데 창이 닫히는 것을 못 봤다
// 화면에서 잰 것은 스킬 company-calendar 의 references/SOURCES.md 「Teams 회의 보내기」 가 든다.
'use strict';
const { say, stopWith, until, sleep, ready, session, finish } = require('./teams_web_page.js');

const TOTAL_SECONDS = 210;         // 한 판의 위 — teams_web.py 의 시한보다 짧아 Edge 를 제 손으로 닫고 끝난다
const FORM_SECONDS = 60;           // 경로를 바꾼 뒤 창이 서기까지(잰 것 1 초 안팎)
const SETTLE_MS = 5000;            // 창이 선 뒤 참석자 · 설명이 다 채워지기까지
const GONE_SECONDS = 15;           // 누른 뒤 창이 닫히기까지(잰 것 1 초 안팎)

let clicked = false;

// ── 화면 안에서 도는 것 ─────────────────────────────────────────────────────

function helpers() {
  const sendButton = () => document.querySelector('[data-tid="calv2-sf-send"]');
  return { sendButton };
}

// 창에 채워진 칸
function filled() {
  const box = document.querySelector('input[aria-label="필수 참석자 추가"]');
  const list = box && box.closest('[role="list"]');
  const editor = document.querySelector('[data-tid="ckeditor"]');
  return {
    title: (document.querySelector('input[placeholder="제목 추가"]') || {}).value,
    times: [...document.querySelectorAll('input[aria-label$="날짜"], input[aria-label$="시간"]')].map(e => e.value),
    people: list ? list.querySelectorAll('[data-tid="CalendarPersonaPill"]').length : -1,
    note: editor ? editor.innerText : '',
  };
}

// ── 한 판 ───────────────────────────────────────────────────────────────

// 설명은 글자와 숫자만 견준다 — 창은 줄바꿈을 문단으로, 겹친 빈칸을 하나로 바꿔 적는다
const bare = s => (s || '').normalize('NFC').replace(/[^\p{L}\p{N}]/gu, '');

// 본 판과 다른 칸 하나를 사람의 말로 — 같으면 빈 글
function differs(got, want) {
  if (got.title !== want.title) return `제목이 「${got.title}」로 섰다`;
  if (got.times.join('|') !== want.times.join('|')) return `시각이 「${got.times.join(' ')}」로 섰다`;
  if (got.people !== want.people) return `참석자가 ${got.people} 명으로 섰다(본 판 ${want.people} 명)`;
  if (bare(got.note) !== bare(want.note)) return '설명이 본 판과 다르게 섰다';
  return '';
}

async function work(page, job) {
  await ready(page);
  await page.run((_, route) => { location.hash = route; }, job.route);
  if (!await until(FORM_SECONDS, () => page.run(h => !!h.sendButton()))) throw stopWith(`「새 모임」 창이 ${FORM_SECONDS} 초 안에 안 섰다`);
  await sleep(SETTLE_MS);
  const why = differs(await page.run(filled), job.expect);
  if (why) return { sent: false, why: `안 보냈다 — ${why}` };
  if (await page.run(h => h.sendButton().disabled || h.sendButton().getAttribute('aria-disabled') === 'true')) return { sent: false, why: '안 보냈다 — 보내기 단추가 잠겨 있다' };
  say({ step: 'clicking' });
  clicked = true;
  await page.run(h => h.sendButton().click());
  if (await until(GONE_SECONDS, () => page.run(h => !h.sendButton()))) return { sent: true, why: '보냈다' };
  return { sent: null, why: `보내기를 눌렀는데 ${GONE_SECONDS} 초 안에 창이 안 닫혔다` };
}

finish(session(TOTAL_SECONDS, helpers, work),
  e => ({ sent: clicked ? null : false, why: (clicked ? '보내기를 누르다 멈췄다 — ' : '안 보냈다 — ') + e.message }));
