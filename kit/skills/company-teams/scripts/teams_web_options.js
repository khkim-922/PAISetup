// 내가 주최한 Teams 회의 하나의 「회의 옵션」을 열어 자동 기록을 켜고, 옵션을 다시 열어 켜진 것을 본 뒤에만 켰다고 답한다 — 두고 쓰는 프로필의 Edge 를 접어 띄워 사람의
// Edge · 앞 창 · 키보드를 안 건드린다. 부르는 쪽은 teams_web.py 의 record_auto 하나다(사람에게 할 말은 거기가 짓는다).
//
// 받는 것(표준 입력, JSON): url 웹 Teams 주소 · profile 두고 쓰는 프로필 폴더 · options 회의 옵션 화면의 주소 · room 회의 방 열쇠(19:meeting_…@thread.v2) ·
//   organizer 참가 링크에 적힌 주최자의 계정 id(모르면 빈 글)
// 내는 것(표준 출력, 한 줄에 JSON 하나): {edge: pid} · {open: true} · {step: "clicking"} 저장을 누르기 직전 · 끝에 {auto, why, login} —
//   on 켰고 다시 열어 봤다 · was_on 이미 켜져 있어 아무것도 안 눌렀다 · not_organizer · no_option 칸이 없거나 잠겼다 ·
//   false 저장을 안 눌렀다(login 이면 로그인을 묻는 화면에서 멈췄다) · null 눌렀는데 켜진 것을 못 봤다
// ⚠ 주소의 주최자 자리에는 늘 내 계정을 넣는다 — 남이 주최한 회의는 옵션이 안 열려 손댈 수 없다
// 화면에서 잰 것과 안 잰 것은 references/SOURCES.md 「회의 — 옵션 화면과 통화 글」 이 든다.
'use strict';
const { say, stopWith, until, sleep, ready, where, press, session, finish } = require('./teams_web_page.js');

const WANT = 'AutoTranscriptionOnly';      // 켤 값 — 회의록에 드는 것은 전사뿐이라 영상 녹화는 안 남긴다
// 옵션 화면의 자리와 글자 — 화면이 바뀌면 여기만 고친다. LABELS 는 칸에 서는 글자이고 열쇠는 고를 줄의 data-tid 다(주소의 language 가 한국어로 못 박는다)
const SEL = {
  account: '.table[data-test-id*="@"]',    // 계정 고르기 화면의 계정 칸
  field: '#AutoRecordAndTranscribeMode',
  option: '[role="option"]',
  tab: '녹음/녹화 및 대화 내용 기록',        // 칸이 든 탭
  save: '저장',
  denied: '모임 설정을 변경할 권한이 없습니다',      // 내가 주최자가 아닐 때 칸 대신 서는 말
};
const LABELS = { AutoRecordingAndTranscription: '녹음/녹화 및 대화 내용 기록', AutoTranscriptionOnly: '대화 내용 기록만', Off: '꺼짐' };
const WRITES = [LABELS.AutoTranscriptionOnly, LABELS.AutoRecordingAndTranscription];      // 전사가 도는 값 — 이미 이것이면 그대로 둔다

const TOTAL_SECONDS = 210;         // 한 판의 위 — teams_web.py 의 시한보다 짧아 Edge 를 제 손으로 닫고 끝난다
const OPEN_SECONDS = 45;           // 옵션 주소로 간 뒤 화면이 서기까지 — 계정 고르기를 거친다
const FIELD_SECONDS = 20;          // 화면이 선 뒤 칸이 서기까지 — 다 지나도 없으면 없는 칸이다
const SETTLE_MS = 2000;            // 칸의 글자가 이만큼 안 바뀌면 다 읽어 온 것이다
const STEP_SECONDS = 8;            // 누른 뒤 고를 줄 · 고른 값이 서기까지
const SAVE_SECONDS = 20;           // 저장을 누른 뒤 단추가 다시 잠기기까지

let clicked = false;

// ── 화면 안에서 도는 것 ─────────────────────────────────────────────────────

// 화면 안의 함수가 다 첫 인자로 받는 도우미. 찾는 것마다 배열을 낸다 — 하나일 때만 누른다
function inPage(SEL) {
  const tidy = s => (s || '').replace(/\s+/g, ' ').trim();
  const all = css => [...document.querySelectorAll(css)].filter(e => e.getClientRects().length > 0);
  const called = (css, text) => all(css).filter(e => tidy(e.textContent) === text);
  const locked = e => e.disabled || e.getAttribute('aria-disabled') === 'true';
  const field = () => all(SEL.field);
  const option = value => all(`${SEL.option}[data-tid="${value}"]`);
  const tab = () => called('[role="tab"], a, button', SEL.tab).slice(0, 1);
  const save = () => called('button', SEL.save);
  const tile = () => all(SEL.account);
  const denied = () => !!document.body && document.body.innerText.includes(SEL.denied);
  const value = () => { const e = field()[0]; return e ? tidy(e.value || e.textContent) : ''; };
  return { locked, field, option, tab, save, tile, denied, value };
}
const helpers = `() => (${inPage})(${JSON.stringify(SEL)})`;

// 이 화면에 로그인한 내 계정 — 저장된 값 가운데 계정 id 와 테넌트를 하나씩만 든 것에서 읽는다. 못 읽으면 undefined
function account() {
  const only = (text, name) => { const got = new Set([...text.matchAll(new RegExp(`\\\\*"${name}\\\\*"\\s*:\\s*\\\\*"([0-9a-f-]{36})`, 'gi'))].map(m => m[1].toLowerCase())); return got.size === 1 ? [...got][0] : ''; };
  for (const store of [localStorage, sessionStorage]) for (let i = 0; i < store.length; i++) {
    const text = store.getItem(store.key(i)), oid = only(text, 'oid'), tid = only(text, 'tid');
    if (oid && tid) return { oid, tid };
  }
}

// 지금 선 것 — 떠나온 화면이 아직 서 있으면 빈 글
function place(h) {
  if (window.leaving) return '';
  if (h.field().length) return 'field';
  if (h.denied()) return 'denied';
  if (h.tile().length) return 'account';
  return h.save().length ? 'open' : '';
}

// ── 움직임 ──────────────────────────────────────────────────────────────────

const optionsUrl = (base, who, room) => `${base}?organizerId=${who.oid}&tenantId=${who.tid}&threadId=${encodeURIComponent(room)}&messageId=0&language=ko-KR`;

// 그 회의의 옵션을 새로 연다 — field 칸이 섰다 · denied 내가 주최자가 아니다 · none 화면은 섰는데 칸이 없다. 안 서면 던진다
async function openOptions(page, who, job) {
  await page.run((_, url) => { window.leaving = true; location.href = url; }, optionsUrl(job.options, who, job.room));
  let at = '', chosen = false;
  const stood = () => until(OPEN_SECONDS, async () => {
    at = await page.run(place);
    if (at === 'account' && !chosen) { await press(page, 'tile', '', '계정 고르기 화면의 내 계정'); chosen = true; }
    return at && at !== 'account';
  });
  if (!await stood()) {
    const { host, login } = await where(page);
    throw Object.assign(stopWith(`회의 옵션 화면이 ${OPEN_SECONDS} 초 안에 안 섰다(지금 화면 ${host})`), { login });
  }
  if (at !== 'open') return at;
  let turned = false;
  return await until(FIELD_SECONDS, async () => {
    if (!turned && await page.run(h => !h.field().length && h.tab().length)) { await press(page, 'tab', '', '녹음 탭'); turned = true; }
    return page.run(h => h.field().length);
  }) ? 'field' : 'none';
}

// 칸에 선 글자 — 다 읽어 올 때까지 기다린다
async function shownValue(page) {
  let old = '';
  await until(FIELD_SECONDS, async () => {
    const now = await page.run(h => h.value());
    if (now && now === old) return true;
    old = now;
    await sleep(SETTLE_MS);
    return false;
  });
  return old;
}

// 값을 골라 저장한다 — 저장을 누르기 전까지는 아무것도 안 바뀐다
async function choose(page) {
  await press(page, 'field', '', '자동 기록 칸');
  if (!await until(STEP_SECONDS, () => page.run((h, v) => h.option(v).length === 1, WANT))) throw stopWith('자동 기록 칸을 눌렀는데 고를 줄이 안 섰다');
  await press(page, 'option', WANT, `「${LABELS[WANT]}」 줄`);
  if (!await until(STEP_SECONDS, () => page.run((h, label) => h.value() === label && h.save().length === 1 && !h.locked(h.save()[0]), LABELS[WANT]))) {
    throw stopWith('값을 골랐는데 저장할 수 있게 안 바뀌었다');
  }
  await press(page, 'save', '', '「저장」', () => { clicked = true; say({ step: 'clicking' }); });
  await until(SAVE_SECONDS, () => page.run(h => h.save().length === 1 && h.locked(h.save()[0])));
}

async function work(page, job) {
  await ready(page);
  const who = await page.run(account);
  if (!who) throw stopWith('웹 Teams 화면에서 내 계정을 못 읽었다');
  const at = job.organizer && job.organizer !== who.oid ? 'denied' : await openOptions(page, who, job);
  if (at === 'denied') return { auto: 'not_organizer', why: '이 회의의 주최자가 아니다' };
  if (at === 'none') return { auto: 'no_option', why: '옵션 화면에 자동 기록 칸이 없다' };
  const now = await shownValue(page);
  if (WRITES.includes(now)) return { auto: 'was_on', why: `「${now}」 로 켜져 있다` };
  if (await page.run(h => h.locked(h.field()[0]))) return { auto: 'no_option', why: '자동 기록 칸이 잠겨 있다' };
  if (now !== LABELS.Off) throw stopWith(`자동 기록 칸이 「${now}」이라 바꾸지 않았다`);
  await choose(page);
  const again = await openOptions(page, who, job) === 'field' && await until(FIELD_SECONDS, () => page.run((h, label) => h.value() === label, LABELS[WANT]));
  return again ? { auto: 'on', why: '다시 열어 켜진 것을 봤다' }
    : { auto: null, why: `저장을 눌렀는데 옵션을 다시 여니 켜져 있지 않다(「${await page.run(h => h.value()).catch(() => '')}」)` };
}

finish(session(TOTAL_SECONDS, helpers, work),
  e => ({ auto: clicked ? null : false, login: !clicked && !!e.login, why: (clicked ? '저장을 누른 뒤 멈췄다 — ' : '') + e.message }));
