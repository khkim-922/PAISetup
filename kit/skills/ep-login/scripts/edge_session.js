// 사람이 이미 로그인해 둔 Edge 에서 창 없이 사내 쿠키를 받아 세션 파일로 쓴다 — 평소 Edge 를 먼저, 안 되면 포트를 연 Edge 를 보고, 메일 · 문서함이 정말 서나를 어떻게 가르나, 문서함으로 넘어가는 화면을 몇 걸음까지 따라가나, 어떤 쿠키를 남기나, 못 섰을 때의
// 종료 값과 까닭이 여기서 정해진다. 새로 로그인하지 않고 창 · 탭을 열지 않는다(`--ecm-tab` 만 탭 하나를 잠깐 연다). 몇 번을 불러도 같다. 첫 출처는 사람의 평소 Edge 가 디스크에 남긴 쿠키다(ordinary_jar.js — 포트 없이 · 그
// Edge 에 아무것도 안 되쓴다). 그것으로 꼭 서야 하는 앱이 다 서지 않을 때만 디버깅 포트를 연 Edge 에 붙어 받는다 — 떨어진 까닭은 표준 오류의 「평소 Edge 쿠키로 못 섰다 — …」 한 줄이다.
//
// 부르는 꼴:
//     node edge_session.js [세션 파일] [domino] [ecm] [--ecm-tab] [--lent] [--skip-ordinary]
//   세션 파일 — 안 주면 MAILBOX_COOKIES, 그것도 없으면 places.json 의 기본 자리(홈). 부르는 쪽은 인자 없이 부르고 종료 0 의
//     끝 줄에서 경로를 읽는다. git 저장소 안의 자리는 거절한다(종료 1).
//   domino · ecm — 이번에 꼭 서야 하는 앱. 안 주면 domino 다. ECM 세션은 `ecm` 을 준 판에서만 받는다.
//   --ecm-tab — 조용한 ECM 받기가 안 설 때만 쓰는 갈래. 사람의 Edge 에 뒤쪽 탭 하나를 열어 SSO 넘김을 거치고 닫는다 — 사람이
//     아는 자리(입구 ep_login.js)에서만 준다.
//   --lent — --ecm-tab 과 함께. 붙을 Edge 가 평소 Edge 의 로그인을 빌려 쓰는 판이다 — 넘김이 로그인 화면에 닿으면 탭을 안 열고 3 으로 끝난다. 그 탭은
//     통합 인증으로 스스로 새로 로그인해 빌려 준 사람의 로그인을 끊는다.
//   --skip-ordinary — 평소 Edge 의 쿠키를 안 보고 포트 Edge 부터 본다. 로그인 뒤 받기를 되풀이하는 입구만 준다 — 되풀이마다 쿠키 저장소를
//     떠내지 않게.
//
// 환경변수 — 다 없어도 된다. 이름 · 기본값 · 뜻은 회사 자리 값(ep_places.js 의 settings) 한 자리가 든다.
//
// 내는 것 — 세션 파일(Playwright 저장 상태 꼴 {"cookies": [...], "origins": []} · 회사 도메인의 쿠키만 — 그 쿠키를 받은 Edge 의 포트를
//   "edgePort" 칸에(평소 Edge 쿠키로 받았으면 그 칸이 없다), 메일 서버 첫 화면이 댄 그 사람의 메일 파일 서버를 "mailHome" 칸에 함께 적는다. 꼴은 session_file.js 가 든다). 종료 0 이면 표준 출력의
//   끝 줄이 그 파일의 절대 경로 하나다(앞 줄들은 사람이 읽는 경과). 종료 값은 닫힌 다섯이다(ep_exit.js 의 EXIT):
//   0 파일이 지금 산 세션을 든다 — 새로 썼거나, Edge 에 못 붙었는데 남은 파일이 아직 산다(그때는 파일을 안 고친다)
//   2 Edge 에 못 붙었고 남은 파일로도 안 섰다. 남은 파일이 있으면 그 절대 경로를 끝 줄로 낸다 — 부르는 쪽이 한 번 써 보고 서버가
//     안 받을 때만 ep-login 을 가리킨다
//   3 붙었지만 꼭 서야 하는 앱이 로그인이 안 됐다(ECM 넘김이 로그인 화면에서 멈춘 판도). 파일은 안 고친다
//   4 로그인은 섰는데(붙은 Edge · 평소 Edge · 남은 파일) ECM 만 못 받았다 — 다시 로그인할 일이 아니다. 파일은 안 고친다. 평소 Edge 의 로그인으로 난 4 는
//     입구가 IPC 로 부른 판이면 넘김이 새로 받은 쿠키까지 든 통을 그 줄로 낸다({ jar }) — 입구가 그것을 포트 창에 넣는다
//   1 그 밖 — 설정(주소 · 인자 · 저장소 안의 자리) · Node 판 · 도구 고장 · 메일 서버가 답하지 않아(시한 · 못 닿음) 로그인이 끊겼는지
//     모른다(로그인 전으로 안 낸다. 남은 파일이 있으면 2 로 그 경로를 내고 같은 까닭을 싣는다)
//   종료 2 · 3 · 4 와 서버가 답이 없던 1 은 표준 오류의 끝에 「다음: …」 한 줄을 낸다(그 밖의 1 은 까닭만). 이 값의 뜻을 바꾸면 스킬 ep-login 과 부르는 스킬들을
//   같은 판에 고친다.
// 어느 Edge 에 붙나 · 어떻게 붙나 · ECM 넘김 따라가기 · 무엇을 파일에 남기나는 references/DESIGN.md 가 든다.
//
// ⚠ 세션 파일은 사내 앱의 열쇠다 — 저장소 밖(홈)에 두고 남에게 넘기지 않는다. 다 쓴 PC · 남에게 넘길 PC 에서는 지운다.
// ⚠ 디버깅 포트는 이 PC 의 다른 프로그램도 쓸 수 있다 — 127.0.0.1 에만 열고, 이 손은 127.0.0.1 로만 붙는다.
//
// 필요한 것: Node 22 이상(내장 WebSocket · fetch). npm 꾸러미는 안 든다.

'use strict';
const fs = require('fs');
const path = require('path');
const http = require('http');
const https = require('https');

// 회사 자리 값 · 볼 포트 · CDP 한 줄 · 종료 값은 입구와 함께 쓰는 바탕이다
const { settings, onLoginScreen } = require('./ep_places.js');
const { version, portsToSee } = require('./edge_process.js');
const { sleep, edgeLine } = require('./edge_cdp.js');
const { EXIT, SAID, Exit, needNode } = require('./ep_exit.js');
// 세션 파일의 자리와 꼴(받은 Edge 의 포트 칸까지)은 Edge 줄(edge_cdp.js)과 함께 보는 바탕이다
const { sessionPath, sessionState, HOME_FORM } = require('./session_file.js');
// 평소 Edge 의 쿠키 통 — 세션의 첫 출처
const { ordinaryJar, JarError } = require('./ordinary_jar.js');
const SESSION_CHECK = '/common/lib_f.nsf/checksessionstatus?Openpage';             // Domino 의 세션 확인 주소 — 웹메일이 수십 초마다 부른다
// 메일 서버 첫 화면(/)의 두 값 — 산 세션이면 그 사람의 메일 파일 경로와 그 파일이 사는 서버를 든다(끊긴 세션은 그 줄이 없는 화면이다).
// 메일 파일은 클러스터의 한 서버에만 살아, 그 사람의 웹메일 화면은 설정한 메일 서버가 아니라 이 서버에 선다
const MAILFILE_IN_ROOT = /var\s+mailfile\s*=\s*"[^"]+\.nsf"/i;
const MAILSERVER_IN_ROOT = /var\s+mailserver\s*=\s*"([\w.:-]+)"/i;
const MAX_HOPS = 12;                 // 따라가기의 걸음 상한 — 정상 넘김보다 넉넉하고, 같은 화면을 도는 넘김은 여기서 끊긴다
const APPS = ['domino', 'ecm'];      // 앱의 차례 — 세우기 · 말이 이 차례다(부른 인자의 차례가 아니다)
// 따라가다 멈춘 까닭 — 닫힌 다섯(nextStep 의 stop 은 LOGIN · END 와 같은 글자다)
const FOLLOW = { END: 'end', LOGIN: 'login', OUTSIDE: 'outside', NO_ANSWER: 'no-answer', HOPS: 'hops' };
// ECM 넘김이 멈춘 까닭(follow 의 답) → 사람의 말. login 은 여기 없다 — 로그인 화면에 닿은 판은 종료 3 이다
const HANDOFF_WORD = { [FOLLOW.END]: '넘김 화면을 따라가지 못했다', [FOLLOW.OUTSIDE]: '회사 밖 주소로 넘어갔다',
  [FOLLOW.NO_ANSWER]: '서버가 답하지 않았다', [FOLLOW.HOPS]: '넘김이 걸음 상한을 넘었다' };
const OPEN_MS = 5000;                // 브라우저 자리 웹소켓이 열리는 시한
const CALL_MS = 10000;               // CDP 부름 하나의 시한
const POLL_MS = 1000;                 // 문서함 넘김에 연 탭이 섰나 다시 보는 사이(ms)
const CLOSE_ROUNDS = 2;              // --ecm-tab 의 탭 닫기를 되풀이하는 수
const CLOSE_MS = 3000;               // 닫은 탭이 사라지기를 기다리는 시한(한 번마다)
const CLOSE_POLL_MS = 200;            // 닫은 탭이 사라졌나 다시 보는 사이(ms)
const LINE = edgeLine({ fail: EXIT.TOOL, noEdge: EXIT.NO_EDGE, seconds: CALL_MS / 1000 });   // 브라우저 자리의 CDP 한 줄

// ── 쿠키 ─────────────────────────────────────────────────────────────────
// 안의 꼴은 Playwright 저장 상태의 쿠키 꼴이다 — domain 이 「.」으로 시작하면 도메인 쿠키, 아니면 그 호스트에만 실린다(CDP 도 같다)

const bare = domain => String(domain || '').toLowerCase().replace(/^\./, '');

function under(host, domain) {
  host = String(host || '').toLowerCase();
  domain = bare(domain);
  return Boolean(domain) && (host === domain || host.endsWith('.' + domain));
}

// 파일에 남길 쿠키인가 — 회사 도메인 안 · 로그인 화면 호스트가 제 이름으로 받은 것이 아니다
function keep(cookie, cfg) {
  const domain = bare(cookie.domain);
  return under(domain, cfg.domain) && !cfg.loginHosts.includes(domain);
}

function sentTo(cookie, url) {
  const host = url.hostname.toLowerCase();
  const domain = String(cookie.domain || '').toLowerCase();
  const hostMatch = domain.startsWith('.') ? under(host, domain) : host === domain;
  if (!hostMatch) return false;
  if (cookie.secure && url.protocol !== 'https:') return false;
  const cpath = cookie.path || '/';
  const upath = url.pathname || '/';
  if (!(upath === cpath || upath.startsWith(cpath.endsWith('/') ? cpath : cpath + '/'))) return false;
  return !(cookie.expires > 0 && cookie.expires < Date.now() / 1000);
}

function cookieHeader(jar, url) {
  return jar.filter(c => sentTo(c, url)).sort((a, b) => (b.path || '').length - (a.path || '').length)
    .map(c => `${c.name}=${c.value}`).join('; ');
}

// Set-Cookie 한 줄을 받아 통에 넣는다(RFC 6265 5.2 · 5.3 의 꼴). 바뀐 쿠키는 changed 에 남겨 Edge 에 되쓴다
function store(jar, changed, line, url) {
  const [pair, ...attrs] = line.split(';');
  const eq = pair.indexOf('=');
  if (eq <= 0) return;
  const cookie = { name: pair.slice(0, eq).trim(), value: pair.slice(eq + 1).trim(), domain: url.hostname.toLowerCase(),
    path: '', expires: -1, httpOnly: false, secure: false, sameSite: 'Lax' };
  let maxAge = null;
  for (const attr of attrs) {
    const i = attr.indexOf('=');
    const key = (i < 0 ? attr : attr.slice(0, i)).trim().toLowerCase();
    const value = i < 0 ? '' : attr.slice(i + 1).trim();
    if (key === 'domain' && value) {
      if (!under(url.hostname, value)) return;                       // 남의 도메인에 쓰려는 쿠키는 브라우저처럼 버린다
      cookie.domain = '.' + bare(value);
    } else if (key === 'path' && value.startsWith('/')) cookie.path = value;
    else if (key === 'expires') { const t = Date.parse(value); if (!Number.isNaN(t)) cookie.expires = t / 1000; }
    else if (key === 'max-age' && /^-?\d+$/.test(value)) maxAge = Number(value);
    else if (key === 'secure') cookie.secure = true;
    else if (key === 'httponly') cookie.httpOnly = true;
    else if (key === 'samesite') cookie.sameSite = /^strict$/i.test(value) ? 'Strict' : /^none$/i.test(value) ? 'None' : 'Lax';
  }
  if (!cookie.path) {
    const dir = url.pathname.slice(0, url.pathname.lastIndexOf('/'));
    cookie.path = dir || '/';
  }
  if (maxAge !== null) cookie.expires = maxAge <= 0 ? 1 : Date.now() / 1000 + maxAge;
  const same = c => c.name === cookie.name && c.domain === cookie.domain && c.path === cookie.path;
  for (let i = jar.length - 1; i >= 0; i--) if (same(jar[i])) jar.splice(i, 1);
  for (let i = changed.length - 1; i >= 0; i--) if (same(changed[i])) changed.splice(i, 1);
  changed.push(cookie);
  if (!(cookie.expires > 0 && cookie.expires < Date.now() / 1000)) jar.push(cookie);
}

// CDP 의 쿠키 → 저장 상태 꼴. SameSite 가 없으면 Lax — Chromium 이 SameSite 없는 쿠키를 다루는 기본값이다
function fromCdp(c) {
  return { name: c.name, value: c.value, domain: c.domain, path: c.path || '/', expires: c.session ? -1 : c.expires,
    httpOnly: Boolean(c.httpOnly), secure: Boolean(c.secure), sameSite: c.sameSite || 'Lax' };
}

function toCdp(c) {
  const param = { name: c.name, value: c.value, path: c.path, secure: c.secure, httpOnly: c.httpOnly, sameSite: c.sameSite };
  if (c.domain.startsWith('.')) param.domain = c.domain;
  else param.url = `${c.secure ? 'https' : 'http'}://${c.domain}${c.path}`;           // 호스트에만 실리는 쿠키는 url 로 준다
  if (c.expires > 0) param.expires = c.expires;
  return param;
}

// ── 묻기 ─────────────────────────────────────────────────────────────────
// 리다이렉트를 따라가지 않는 GET · POST 하나. 몸은 latin1 로 읽어 바이트를 그대로 둔다(폼 값을 되보낼 때 그 바이트로 보낸다)

function send(cfg, jar, changed, req) {
  const url = new URL(req.url);
  const lib = url.protocol === 'https:' ? https : http;
  const headers = { 'User-Agent': cfg.userAgent || 'Mozilla/5.0', Accept: '*/*' };
  const cookie = cookieHeader(jar, url);
  if (cookie) headers.Cookie = cookie;
  if (req.referer) headers.Referer = req.referer;
  let body = null;
  if (req.body !== undefined && req.body !== null) {
    body = Buffer.from(req.body, 'latin1');
    headers['Content-Type'] = 'application/x-www-form-urlencoded';
    headers['Content-Length'] = body.length;
    if (req.referer) headers.Origin = new URL(req.referer).origin;
  }
  return new Promise(resolve => {
    const r = lib.request(url, { method: req.method || 'GET', headers, timeout: cfg.requestMs }, res => {
      for (const line of [].concat(res.headers['set-cookie'] || [])) store(jar, changed, line, url);
      const chunks = [];
      res.on('data', chunk => chunks.push(chunk));
      res.on('end', () => resolve({ url, status: res.statusCode, type: String(res.headers['content-type'] || ''),
        location: res.headers.location || '', body: Buffer.concat(chunks).toString('latin1') }));
      res.on('error', () => resolve(null));
    });
    r.on('timeout', () => r.destroy());
    r.on('error', () => resolve(null));
    if (body) r.write(body);
    r.end();
  });
}

const unescape = s => s.replace(/&(amp|quot|#39|apos|lt|gt);/g, (_, e) => ({ amp: '&', quot: '"', '#39': "'", apos: "'", lt: '<', gt: '>' })[e]);
const attr = (tag, name) => {
  const m = new RegExp(`\\b${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, 'i').exec(tag);
  return m ? unescape(m[1] ?? m[2] ?? m[3]) : null;
};
// latin1 글자(바이트 하나씩)를 그대로 퍼센트로 싼다 — 받은 바이트를 바꾸지 않고 되보낸다
const pct = s => Array.from(s, ch => /[A-Za-z0-9\-_.~]/.test(ch) ? ch : '%' + ch.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0')).join('');

// 다음 걸음 — 스스로 제출하는 폼 · location 으로 넘기는 스크립트. 로그인 화면(암호 칸)이면 멈춘다
function nextStep(page) {
  const html = page.body;
  if (/<input[^>]*type\s*=\s*["']?password/i.test(html)) return { stop: 'login' };
  // ECM 첫 화면(index.jsp) — PC 의 ECM 에이전트 웹소켓을 거치지 않는 갈래로 간다. 그 화면이 웹소켓을 못 쓰는 브라우저에 주는
  // 주소(login.do …&USE_WEBSOCKET=F)를 그 화면의 값(actionUrl · jID)으로 짓는다 — 실물 index.jsp 의 IsWebSocket() 갈래
  const ecmAction = /\bactionUrl\s*=\s*'(\/login\.do\?[^']+)'/.exec(html);
  const ecmJid = /\bvar\s+jID\s*=\s*"([^"]+)"/.exec(html);
  if (ecmAction && ecmJid) {
    const context = /\bcontextPath\s*=\s*"([^"]*)"/.exec(html);
    const next = `${context ? context[1] : ''}${ecmAction[1]}&USE_WEBSOCKET=F&JID=${ecmJid[1]}&HID=&WEBSOCKETERRTYPE=DCase`;
    return { method: 'GET', url: new URL(next, page.url).href };
  }
  const form = /<form\b[^>]*>([\s\S]*?)<\/form>/i.exec(html);
  if (form && /\.submit\s*\(\s*\)/.test(html)) {
    const tag = /<form\b[^>]*>/i.exec(form[0])[0];
    const fields = [];
    for (const input of form[1].match(/<input\b[^>]*>/gi) || []) {
      const name = attr(input, 'name');
      const type = (attr(input, 'type') || 'text').toLowerCase();
      if (!name || ['submit', 'button', 'image', 'reset', 'file'].includes(type)) continue;
      if (['checkbox', 'radio'].includes(type) && !/\bchecked\b/i.test(input)) continue;
      fields.push(pct(name) + '=' + pct(attr(input, 'value') || ''));
    }
    // 회사 SSO 넘김 화면은 action 을 비워 두고 스크립트가 숨은 칸 redir_url 의 title 을 action 에 넣어 제출한다 — 빈 action 을 제
    // 주소로 읽으면 같은 화면에 되보내며 돈다
    const redir = /<input\b[^>]*\bid\s*=\s*["']?redir_url\b[^>]*>/i.exec(html);
    const scripted = /\.action\s*=/.test(html) && redir ? attr(redir[0], 'title') : null;
    const target = new URL(attr(tag, 'action') || scripted || page.url.href, page.url);
    if ((attr(tag, 'method') || 'get').toLowerCase() === 'post') return { method: 'POST', url: target.href, body: fields.join('&') };
    target.search = fields.join('&');
    return { method: 'GET', url: target.href };
  }
  const js = /location(?:\.href)?\s*=\s*["']([^"']+)["']|location\.(?:replace|assign)\(\s*["']([^"']+)["']/i.exec(html);
  if (js) return { method: 'GET', url: new URL(unescape(js[1] || js[2]), page.url).href };
  return { stop: 'end' };
}

// 회사 호스트 안에서만 열두 걸음까지 따라간다. 멈춘 까닭을 낸다(끝 · 로그인 · 밖 · 답 없음 · 걸음 초과)
// 같은 화면인가 — 물음표 뒤 · 호스트 대소문자 · 기본 포트 표기는 안 본다
const samePage = (a, b) => a.origin === b.origin && a.pathname === b.pathname;

async function follow(cfg, jar, changed, start, goal = null) {
  let req = { method: 'GET', url: start };
  for (let hop = 0; hop < MAX_HOPS; hop++) {
    const host = new URL(req.url).hostname.toLowerCase();
    if (!under(host, cfg.domain) && !cfg.loginHosts.includes(host)) return FOLLOW.OUTSIDE;
    const page = await send(cfg, jar, changed, req);
    // 답이 없어도 넘어가던 곳이 로그인 화면이면 로그인 전이다 — 앞 서버가 이미 로그인하라고 보냈다(ADFS 의 인증서를 이 손이 못 믿는 PC 도 여기 든다)
    if (!page) return onLoginScreen(req.url, cfg) ? FOLLOW.LOGIN : FOLLOW.NO_ANSWER;
    // 바쁜 서버(5xx)도 답이 없는 것이다 — 메일의 확인 주소만은 서나를 묻는 자리(dominoStands)가 읽는다
    if (page.status >= 500 && req.url !== dominoUrl(cfg)) return onLoginScreen(req.url, cfg) ? FOLLOW.LOGIN : FOLLOW.NO_ANSWER;
    if (page.status >= 300 && page.status < 400 && page.location) {
      req = { method: 'GET', url: new URL(page.location, page.url).href, referer: req.referer };
      continue;
    }
    if (page.status !== 200 || !/html/i.test(page.type)) return FOLLOW.END;
    if (goal && samePage(page.url, goal)) return FOLLOW.END;  // 다다랐다 — 메인 화면의 폼을 따라 되보내지 않는다
    // SSO 가 세션을 모르면 넘김 화면이 로그인 화면 경로로 보낸다 — 암호 칸이 없는 판(모바일의 「로그아웃되었습니다」 mlogin.jsp)도 로그인이다
    if (onLoginScreen(page.url.href, cfg)) return FOLLOW.LOGIN;
    const step = nextStep(page);
    if (step.stop) return step.stop;
    req = { ...step, referer: page.url.href };
  }
  return FOLLOW.HOPS;
}

// ── 앱마다의 확인 ──────────────────────────────────────────────────────────

function listUrl(cfg) {
  const match = /^(https?:\/\/[^/]+\/.+?\.nsf)/i.exec(cfg.mailbox);
  if (!match) throw new Exit(EXIT.TOOL, `MAILBOX_URL 이 메일함 주소(…/이름.nsf)가 아니다: ${cfg.mailbox || '(비었다)'}`);
  return `${match[1]}/${encodeURIComponent(cfg.view)}?ReadViewEntries&count=1`;
}

// Domino — 메일함 주소가 있으면 목록 하나(문서는 안 연다 · 여는 순간 그 메일이 읽음이 된다), 없으면 서버의 세션 확인.
// 끊긴 세션은 200 에 SSO 로 보내는 HTML 이라 상태 코드가 아니라 답의 꼴로 가린다. 바쁜 답(5xx) · 빈 답은 끊긴 증거가 아니라 첫 화면에 한 번 더
// 묻는다(rootLost). 내는 것: 섰다 true · 안 섰다 false · 답이 없어 모른다 null
const dominoUrl = cfg => cfg.mailbox ? listUrl(cfg) : cfg.domino + SESSION_CHECK;
async function dominoStands(cfg, jar, changed) {
  const page = await send(cfg, jar, changed, { url: dominoUrl(cfg) });
  if (!page) return null;
  if (page.status >= 500 || (page.status === 200 && !page.body.trim())) return await rootLost(cfg, jar) ? false : null;
  if (page.status !== 200) return false;
  return cfg.mailbox ? /xml/i.test(page.type) : /"status"\s*:\s*"login"/.test(page.body);
}

// 메일 서버 첫 화면이 끊긴 세션의 꼴인가 — 메일 파일 줄이 없는 화면이다. 첫 화면도 답이 없거나 · 바쁘거나 · 비었으면 거짓(모른다)
async function rootLost(cfg, jar) {
  const page = await send(cfg, jar, [], { url: `${cfg.domino}/` });
  return Boolean(page && page.status === 200 && page.body.trim() && !MAILFILE_IN_ROOT.test(page.body));
}

// 그 세션에 로그인한 사람의 메일 파일이 사는 서버(호스트) — 메일 서버 첫 화면이 대는 값이다. 산 첫 화면이 아니거나(끊긴 세션 · 답 없음) 서버를
// 안 대면 null — 읽는 쪽은 그때 설정한 메일 서버로 본다. 리다이렉트는 안 따라간다(쿠키가 SSO 에 안 실리게)
async function mailHome(cfg, jar, changed) {
  const page = await send(cfg, jar, changed, { url: `${cfg.domino}/` });
  if (!page || page.status !== 200 || !MAILFILE_IN_ROOT.test(page.body)) return null;
  const host = MAILSERVER_IN_ROOT.exec(page.body);
  return host && HOME_FORM.test(host[1]) ? host[1].toLowerCase() : null;
}

// ECM — 메인 화면. 세션이 없으면 302 → /ECM/logout.jsp 다. 내는 것은 dominoStands 와 같다
async function ecmStands(cfg, jar, changed) {
  if (!jar.some(c => sentTo(c, new URL(cfg.ecm)))) return false;
  const page = await send(cfg, jar, changed, { url: cfg.ecm });
  return page && page.status < 500 ? page.status === 200 && /html/i.test(page.type) : null;
}

// SSO 넘김이 가리킬 ECM 첫 화면 — 메인을 가리키면 곧장 logout 으로 튕기고, 첫 화면(<맥락 경로>/index.jsp)이 세션을 세운다.
// 맥락 경로는 ECM_URL 의 첫 경로 칸이다 — 서버 · 포트 · 맥락을 ECM_URL 한 곳에서만 읽는다
const ecmEntry = cfg => { const u = new URL(cfg.ecm); return new URL(`/${u.pathname.split('/')[1]}/index.jsp`, u).href; };
const ecmStart = cfg => `${cfg.sso}${cfg.sso.includes('?') ? '&' : '?'}redir_url=${encodeURIComponent(ecmEntry(cfg))}`;
// 앱마다 「서나 → 안 서면 따라가고 다시 본다」의 재료 — 서나를 묻는 손가락 · 따라갈 첫 주소 · 다다를 화면(없으면 끝까지 따라간다)
const APP_STEPS = {
  domino: { stands: dominoStands, start: dominoUrl, goal: () => null },
  ecm: { stands: ecmStands, start: ecmStart, goal: cfg => new URL(cfg.ecm) },
};

// 앱 하나를 세운다 — 쿠키 통으로 서나 보고, 안 서면 그 앱의 넘김을 따라간 뒤 다시 본다. 내는 것: [섰나(true · false · 답이 없어 모른다 null),
// 따라가다 멈춘 까닭('' 이면 안 따라갔다)] — 넘기던 서버(SSO)가 답이 없던 판 · 메일의 넘김이 제자리를 도는 판(첫 화면도 끊겼다고 안 할 때)도 null 이고,
// 로그인 화면에 닿은 판은 그 앱이 답이 없어도 false 다
async function standUp(cfg, app, jar, changed) {
  const step = APP_STEPS[app];
  if (await step.stands(cfg, jar, changed)) return [true, ''];
  const why = await follow(cfg, jar, changed, step.start(cfg), step.goal(cfg));
  const stood = await step.stands(cfg, jar, changed);
  if (stood) return [true, why];
  if (why === FOLLOW.LOGIN) return [false, why];
  const loops = app === 'domino' && why === FOLLOW.HOPS && !await rootLost(cfg, jar);
  return [stood === null || why === FOLLOW.NO_ANSWER || loops ? null : false, why];
}

// 앱(missing)이 안 선 쿠키 통의 EP 로그인이 사나 — 한 앱이라도 로그인 화면에 닿았으면 끊긴 것(false)이고, 아니면 메일이 가린다: 섰다 true(ECM
// 넘김만 안 된 것이다) · 안 섰다 false · 답이 없어 모른다 null. 메일을 안 받는 부름이면 여기서 한 번 묻는다. 끊긴 것이 확정된 판만 입구가 스스로
// 로그인 창을 띄운다 — 모르는 판에 띄우면 사람의 산 로그인을 끊고, 끊긴 판에 안 띄우면 사람이 로그인할 자리가 없다
async function loginAlive(cfg, missing, stood, stop, jar, changed) {
  if (missing.some(app => stop[app] === FOLLOW.LOGIN)) return false;
  return 'domino' in stood ? stood.domino : (await standUp(cfg, 'domino', jar, changed))[0];
}

// ── Edge 의 브라우저 자리 ────────────────────────────────────────────────────

// 그 포트의 Edge 의 브라우저 자리에 붙는다 — {version, userAgent, call, close} · 못 붙으면 null. call 은 진 답 · 시한을 던진다(도구 고장)
async function browserTarget(cfg) {
  const answer = await version(cfg.port);
  if (!answer || !answer.webSocketDebuggerUrl) return null;
  const cdp = await LINE.connect(answer.webSocketDebuggerUrl, OPEN_MS / 1000).catch(() => null);
  if (!cdp) return null;
  return { version: answer.Browser || '?', userAgent: answer['User-Agent'], call: cdp.send, close: () => { try { cdp.close(); } catch {} } };
}

// 붙은 Edge 의 쿠키를 저장 상태 꼴로 읽는다
const edgeCookies = async browser => (await browser.call('Storage.getCookies')).cookies.map(fromCdp);

// 따라가며 바뀐 쿠키를 Edge 에 되쓴다 — 사람의 Edge 도 같은 세션을 쓴다
const putCookies = (browser, changed) => browser.call('Storage.setCookies', { cookies: changed.map(toCdp) });

// ── 파일 ─────────────────────────────────────────────────────────────────

// 이 손이 쓸 세션 파일 — 자리는 바탕(sessionPath)이 정하고, 그 자리가 git 저장소 안이면 거절한다(종료 1)
function sessionFile(arg) {
  const out = sessionPath(arg);
  for (let dir = path.dirname(out); ; dir = path.dirname(dir)) {
    if (fs.existsSync(path.join(dir, '.git'))) {
      throw new Exit(EXIT.TOOL, `세션 파일 자리가 git 저장소(${dir}) 안이다 — 사내 앱의 열쇠라 저장소 밖(홈)에 둔다: ${out}`);
    }
    if (path.dirname(dir) === dir) break;
  }
  return out;
}

function readFileJar(file) {
  try {
    const state = JSON.parse(fs.readFileSync(file, 'utf8'));
    return Array.isArray(state.cookies) ? state.cookies.filter(c => c && c.name && c.domain) : null;
  } catch { return null; }
}

// 세션 파일을 쓴다 — 남길 쿠키와 그 쿠키를 받은 Edge 의 포트(port) · 메일 파일의 서버(home · 없으면 안 적는다). 내는 것: 남긴 쿠키 수
function write(file, cookies, cfg, port, home) {
  const state = sessionState(cookies.filter(c => keep(c, cfg)), port, home);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const temp = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(temp, JSON.stringify(state));
  fs.renameSync(temp, file);                        // 도중에 죽어도 반쯤 쓴 파일이 안 남는다
  return state.cookies.length;
}

// ── 갈래 ─────────────────────────────────────────────────────────────────

function parseArgs(argv) {
  const opts = { file: null, apps: [], ecmTab: false, lent: false, skipOrdinary: false };
  for (const arg of argv) {
    if (arg === '--ecm-tab') opts.ecmTab = true;
    else if (arg === '--lent') opts.lent = true;
    else if (arg === '--skip-ordinary') opts.skipOrdinary = true;
    else if (APPS.includes(arg)) opts.apps.push(arg);
    else if (arg.startsWith('--')) throw new Exit(EXIT.TOOL, `모르는 선택: ${arg}`);
    else if (!opts.file) opts.file = arg;
    else throw new Exit(EXIT.TOOL, `인자가 남는다: ${arg}`);
  }
  return opts;
}

const say = line => console.log(line);
const label = { domino: 'Domino(메일 · 일정)', ecm: 'ECM' };

// 받기 — 평소 Edge 의 쿠키로 먼저 서 보고, 안 서면 볼 포트의 Edge 에 차례로 붙어 거두고, 붙을 Edge 가 없으면 남은 파일로 선다. 내는 것: EXIT.OK · 안 서면 Exit.
// 평소 Edge 의 로그인이 살았거나 살았는지 모르는 판(fromOrdinary 의 end)은 끝내 못 서도 로그인 전(2 · 3)으로 안 낸다 — 그 값에 입구가 띄우는
// 로그인 창이 사람의 로그인을 끊는다. 평소 Edge 의 로그인이 산 판은 포트 Edge 의 ECM 만 못 받은 4 도 그 end 로 낸다 — 입구가 그 로그인을 포트
// 창에 빌려 준 뒤 탭 갈래를 돈다
async function attach(cfg, opts, file, needed) {
  const ordinary = opts.skipOrdinary ? { stood: false, end: null } : await fromOrdinary(cfg, file, needed);
  if (ordinary.stood) return EXIT.OK;
  const ports = portsToSee(cfg);
  let got;
  try { got = await harvestEach(cfg, opts, file, needed, ports); } catch (error) {
    if (ordinary.end && error instanceof Exit && (error.code === EXIT.NOT_LOGGED_IN || (error.code === EXIT.ECM_HANDOFF && ordinary.end.code === EXIT.ECM_HANDOFF))) throw ordinary.end;
    throw error;
  }
  if (got !== null) return got;
  return leftoverEnd(await leftover(cfg, file, needed), file, ports, ordinary.end);
}

// 평소 Edge 의 쿠키로 선다 — 사람이 평소 Edge 에서 한 로그인을 그대로 쓴다(새로 로그인하지 않아 사람의 화면을 안 끊는다). 꼭 서야 하는 앱이 다
// 서면 파일을 쓴다. 못 읽었거나 · 회사 쿠키가 없거나 · 앱이 안 섰으면 그 까닭을 표준 오류 한 줄(ORDINARY_FELL)로 알린다 — 부른 쪽이 포트 Edge 로 잇는다.
// 내는 것: { stood 섰나, end 그 로그인이 안 끊겼을 수 있는 판의 끝(Exit · ordinaryStanding 이 든다) — 아니면 null }.
// 평소 Edge 에는 아무것도 되쓰지 않고, 파일에 포트를 안 적는다 — 그 세션이 사는 포트 Edge 가 없다
async function fromOrdinary(cfg, file, needed) {
  const got = await ordinaryStanding(cfg, needed);
  if (!got.jar) { fell(got.why); return { stood: false, end: got.end || null }; }
  const { jar } = got;
  const home = await mailHome(cfg, jar, []);
  say(`평소 Edge 의 로그인으로 섰다 — ${needed.map(a => label[a]).join(' · ')}`);
  sayKept(write(file, jar, cfg, null, home));
  say(file);
  return { stood: true, end: null };
}

// 평소 Edge 의 쿠키 통이 꼭 서야 하는 앱을 다 세우나 — 내는 것: { jar } (선 통 · 문서함의 남은 세션 쿠키를 뺐고 넘김이 세운 쿠키가 들었다)
// · { why, end } (why 못 읽었다 · 회사 쿠키가 없다 · 앱이 안 선다 — 사람이 읽는 한 줄 · end 는 로그인이 끊긴 것이 아닌 두 판에만: 메일 서버가 답이
// 없어 모른다 · 메일은 섰는데 ECM 만 안 선다(넘김을 못 따라갔다 · 문서함이나 SSO 가 답이 없다) — loginAlive). 평소 Edge 에는 아무것도 되쓰지 않는다. 받는 손과 포트 창에 쿠키를
// 빌려 주는 손(port_window.js)이 같은 자로 가린다
async function ordinaryStanding(cfg, needed) {
  let jar;
  try { jar = ordinaryJar(cfg); } catch (error) {
    if (!(error instanceof JarError)) throw error;
    return { why: `${SAID.UNREAD}${error.why}) — ${error.message}` };
  }
  if (!jar.length) return { why: '회사 쿠키가 없다 — 평소 Edge 에서 EP 에 로그인하지 않았다' };
  const stood = {}, stop = {};
  for (const app of APPS.filter(a => needed.includes(a))) {
    if (app === 'ecm' && !await ecmStands(cfg, jar, [])) dropStaleEcm(cfg, jar);
    [stood[app], stop[app]] = await standUp(cfg, app, jar, []);
  }
  const missing = missingApps(needed, stood);
  if (!missing.length) return { jar };
  const lead = `${missing.map(a => label[a]).join(' · ')} 이(가) 안 선다 — `;
  const alive = await loginAlive(cfg, missing, stood, stop, jar, []);
  if (alive === null) return { why: `${lead}서버가 답하지 않아 평소 Edge 의 로그인이 사는지 모른다`, end: unanswered(stood) };
  if (alive) return { why: `${lead}로그인은 섰는데 ECM 넘김을 화면 없이 못 따라갔다`, end: borrowedEnd(stop.ecm, jar) };
  return { why: `${lead}평소 Edge 의 로그인이 끊겼다` };
}

// 답이 없어 로그인이 사는지 모르는 끝의 까닭 — 입구(ep_login.js)가 이 말(SAID.UNANSWERED)로 스스로 로그인 창을 띄울지를 가린다
const UNSURE_WHY = '로그인이 끊겼는지 모른다. 사내망 밖이거나, 그 서버가 느리거나 멈췄거나 바쁘거나(HTTP 5xx · 빈 답), 그 서버가 브라우저로만 닿는 PC 다';
// 메일 서버가 답하지 않은 판의 멈춤 — 로그인 전이 아니다. stood 는 앱마다 섰나(답이 없던 앱을 함께 댄다)
const unanswered = stood => new Exit(EXIT.TOOL, `${SAID.UNANSWERED}(${APPS.filter(a => a === 'domino' || stood[a] === null).map(a => label[a]).join(' · ')}) — ${UNSURE_WHY}. ` +
  '다음: 사내망 안이면 스킬 ep-login 의 입구(login.sh)를 부른다 — 창을 안 띄운 채 잠깐 다시 받아 보고, 그래도 답이 없으면 사람이 로그인 창을 고를 길을 댄다');
const isUnanswered = error => error instanceof Exit && error.message.includes(SAID.UNANSWERED);

// 평소 Edge 의 로그인으로 메일은 섰는데 ECM 넘김만 못 따라간 끝의 까닭과 「다음」
const borrowedHandoff = why => `${SAID.BORROWED}(${HANDOFF_WORD[why] || why}). 다음: 스킬 ep-login 의 입구(login.sh ecm)가 그 로그인을 포트 창에 빌려 주고 탭 하나를 잠깐 열어 받는다`;

// 그 끝 — 넘김이 새로 받은 쿠키까지 든 통(jar)을 단다. SSO 는 넘길 때마다 토큰을 갈 수 있어, 디스크의 쿠키를 다시 떠내 빌려 주면 옛 토큰이 실린다
const borrowedEnd = (why, jar) => Object.assign(new Exit(EXIT.ECM_HANDOFF, borrowedHandoff(why)), { jar });

// 평소 Edge 쿠키로 못 선 까닭 한 줄 — 표준 오류에 낸다(표준 출력의 끝 줄은 세션 파일 경로만 든다). 입구가 포트 Edge 로 떨어진 까닭을 이 줄에서 읽는다
const ORDINARY_FELL = '평소 Edge 쿠키로 못 섰다 —';
const fell = why => console.error(`${ORDINARY_FELL} ${why}`);

// ECM 이 안 받는 남은 세션 쿠키를 뺀다 — 평소 Edge 에는 지난번 문서함 화면의 세션 쿠키가 남아, 그것을 실은 채로는 SSO 넘김이 새 세션을 안 세운다.
// ECM 호스트에만 실리는 그 이름의 쿠키만 뺀다 — 같은 호스트에 사는 다른 앱의 쿠키 · 도메인 쿠키(SSO 의 것)는 둔다
const ECM_SESSION_COOKIE = 'JSESSIONID';
function dropStaleEcm(cfg, jar) {
  const url = new URL(cfg.ecm);
  for (let i = jar.length - 1; i >= 0; i--) {
    if (jar[i].name === ECM_SESSION_COOKIE && !jar[i].domain.startsWith('.') && sentTo(jar[i], url)) jar.splice(i, 1);
  }
}

// 볼 포트마다 붙어 거둔다 — 꼭 서야 하는 앱이 다 선 첫 Edge 의 답(EXIT.OK)을 낸다. 붙은 Edge 가 다 안 섰으면 처음 붙은 Edge 의 멈춤을
// 던지고(사람이 평소 쓰는 창이 먼저다 · 그것이 로그인 전이고 다른 Edge 에서 서버가 답이 없었으면 답이 없던 쪽), 붙은 Edge 가 없으면 null
async function harvestEach(cfg, opts, file, needed, ports) {
  let attached = 0, first = null, silent = null;
  for (const port of ports) {
    const browser = await browserTarget({ ...cfg, port });
    if (!browser) continue;
    try {
      // --ecm-tab 은 처음 붙은 Edge 에서만 연다 — 사람이 그 탭을 보는 한 자리여야 한다
      return await harvest(cfg, { ...opts, ecmTab: opts.ecmTab && attached === 0 }, file, needed, browser, port);
    } catch (error) {
      if (isUnanswered(error)) silent = silent || error;
      else if (!(error instanceof Exit) || ![EXIT.NOT_LOGGED_IN, EXIT.ECM_HANDOFF].includes(error.code)) throw error;
      first = first || error;
    } finally {
      attached += 1;
      browser.close();                               // 브라우저 자리의 연결만 끊는다 — Edge 와 그 세션은 산다
    }
  }
  if (first) throw silent && first.code === EXIT.NOT_LOGGED_IN ? silent : first;
  return null;
}

// 남은 세션 파일의 상태 — 닫힌 다섯
const LEFTOVER = {
  ALIVE: 'alive',          // 꼭 서야 하는 앱이 다 그 파일로 선다
  DEAD: 'dead',            // 파일은 있는데 안 선다(못 읽었거나 서버가 안 받았다)
  ECM_SILENT: 'ecm-silent',   // 그 파일로 메일은 서는데 문서함 서버만 답이 없다
  UNSURE: 'unsure',        // 파일은 있는데 서버가 답이 없어 사는지 모른다
  NONE: 'none',            // 파일이 없다
};

// 쿠키 통으로 꼭 서야 하는 앱이 다 서나 — 앞 앱이 안 서면 뒤 앱은 안 묻는다. 통은 안 고친다. 답이 없어 모르면 null
async function jarStands(cfg, jar, needed) {
  const scratch = [];
  let alive = true;
  for (const app of needed) alive = alive && await APP_STEPS[app].stands(cfg, jar, scratch);
  return alive;
}

// 남은 세션 파일의 상태를 가린다 — 읽고 · 서나 묻고 · 없으면 있나를 본다. 파일은 안 고친다. ECM 을 받는 부름에 답이 없으면 메일에 묻는다 —
// 메일이 안 받는 파일이면 그 로그인이 끊긴 것이고, 받으면 문서함만 답이 없는 것이다
async function leftover(cfg, file, needed) {
  const jar = readFileJar(file);
  let stood = Boolean(jar && jar.length) && await jarStands(cfg, jar, needed);
  if (stood === null && needed.includes('ecm')) {
    const mail = await dominoStands(cfg, jar, []);
    if (mail) return LEFTOVER.ECM_SILENT;
    if (mail === false) stood = false;
  }
  if (stood) return LEFTOVER.ALIVE;
  return !fs.existsSync(file) ? LEFTOVER.NONE : stood === null ? LEFTOVER.UNSURE : LEFTOVER.DEAD;
}

// 남은 파일의 상태를 이 손의 끝으로 옮긴다 — 산 파일은 그 경로로 0, 아니면 2. 남은 파일이 있으면 그 경로를 끝 줄로 낸다 — 이 손이 그
// 파일을 못 가렸어도(서버가 답을 안 줬다) 부르는 쪽이 한 번 써 보고, 서버가 안 받을 때만 스킬 ep-login 을 가리킨다. ordinary 는 평소 Edge 의
// 로그인이 살았거나 모르는 판의 끝(fromOrdinary 의 end) — ECM 만 못 받은 4 와, 써 볼 파일이 없는 판은 그것으로 끝난다.
// 그 파일로 메일은 서는데 문서함만 답이 없으면 다시 로그인할 일이 아니라 4 다
function leftoverEnd(state, file, ports, ordinary) {
  if (state === LEFTOVER.ALIVE) { say(SAID_LEFTOVER_ALIVE); say(file); return EXIT.OK; }
  if (ordinary && (ordinary.code === EXIT.ECM_HANDOFF || state === LEFTOVER.NONE)) throw ordinary;
  if (state === LEFTOVER.ECM_SILENT) throw new Exit(EXIT.ECM_HANDOFF, ECM_SILENT_SAID);
  if (state !== LEFTOVER.NONE) say(file);
  throw new Exit(EXIT.NO_EDGE, state === LEFTOVER.UNSURE || ordinary ? UNSURE_SAID : NO_EDGE_SAID(state, ports));
}

const SAID_LEFTOVER_ALIVE = 'Edge 에 못 붙었지만 남은 세션 파일이 아직 산다';
// Edge 에 못 붙은 끝의 까닭과 「다음」 — 남은 파일이 있었으면 그것으로도 안 섰다고 덧붙인다
const NO_EDGE_SAID = (state, ports) => `Edge 에 못 붙었다 — 127.0.0.1:${ports.join(' · ')} 에 디버깅 포트가 없다` +
  (state === LEFTOVER.DEAD ? '(남은 세션 파일로도 확인이 안 섰다)' : '') +
  '. 다음: 사내망 안인지 먼저 본다(밖이면 Edge 를 띄워도 안 선다) — 안이면 스킬 ep-login 의 입구(login.sh)가 ep-login 용 Edge 창 하나를 포트와 로그인 탭으로 띄운다(사람의 Edge 는 그대로 둔다)';

// 서버가 답이 없어 남은 파일(이나 평소 Edge 의 로그인)이 사는지 모르는 끝
const UNSURE_SAID = `${SAID.UNANSWERED} — 남은 세션 파일이나 평소 Edge 의 ${UNSURE_WHY}. 다음: 끝 줄의 파일을 한 번 써 본다`;

// 남은 파일로 메일은 서는데 문서함 서버만 답이 없는 끝
const ECM_SILENT_SAID = `${SAID.ECM_SILENT} — 다시 로그인할 일이 아니다. 다음: 잠시 뒤 다시 부른다`;

// 붙은 Edge 하나에서 거둔다 — 쿠키를 받아 꼭 서야 하는 앱을 세우고, 바뀐 쿠키를 되쓰고, 앱마다의 말 뒤에 끝 상태대로 파일을 쓰거나
// 멈춘다(Exit 3 · 4)
async function harvest(cfg, opts, file, needed, browser, port) {
  cfg.userAgent = browser.userAgent;
  sayAttached(browser.version, port);
  const jar = await edgeCookies(browser);
  const changed = [];
  const stood = {}, why = {};
  // ECM 은 부른 쪽이 `ecm` 을 줄 때만 세운다 — 메일 · 일정만 쓰는 판이 ECM 넘김(최대 열두 걸음)을 매번 치르지 않게
  for (const app of APPS.filter(a => needed.includes(a))) [stood[app], why[app]] = await standUp(cfg, app, jar, changed);
  const home = await mailHome(cfg, jar, changed);
  if (changed.length) await putCookies(browser, changed);
  const tabbed = wantsEcmTab(needed, stood, why, opts);
  if (tabbed) stood.ecm = await ecmTab(cfg, browser, jar);
  const states = appStates(needed, stood, why.ecm, tabbed);
  sayApps(states);
  const missing = missingApps(needed, stood);
  if (missing.length) {
    const end = await missingEnd(cfg, opts, browser, jar, missing, stood, why);
    if (end === null) throw unanswered(stood);
    throw new Exit(end, notStood(end, missing, states.ecm));
  }
  sayKept(write(file, jar, cfg, port, home));
  say(file);                                         // 끝 줄 — 부르는 쪽이 이 경로를 읽는다
  return EXIT.OK;
}

// ECM 을 탭 갈래로 한 번 더 받나 — 꼭 서야 하는데 조용히 안 섰고, 부른 쪽이 탭을 허락했다(--ecm-tab). 빌린 로그인(--lent)의
// 넘김이 로그인 화면에 닿았으면 안 연다 — 그 탭이 새로 로그인하면 빌려 준 사람의 로그인이 끊긴다
const wantsEcmTab = (needed, stood, why, opts) => needed.includes('ecm') && !stood.ecm && opts.ecmTab && !(opts.lent && why.ecm === FOLLOW.LOGIN);

// 꼭 서야 하는데 안 선 앱 — 부른 쪽이 준 차례로
const missingApps = (needed, stood) => needed.filter(app => !stood[app]);

// 꼭 서야 하는 앱이 안 선 Edge 의 끝 — 로그인은 섰는데 ECM 만 안 섰다(ECM_HANDOFF — 3 으로 내면 부르는 쪽이 사람에게 다시 로그인을 청한다) ·
// 로그인이 끊겼다(NOT_LOGGED_IN) · 메일 서버가 답이 없어 모른다(null). ECM 만 받는 부름의 넘김이 로그인 화면에 안 닿았으면 먼저 4 로 내 탭 갈래를
// 돌게 한다 — 브라우저는 이 손이 못 닿는 SSO 에도 닿는다. 탭으로도 안 선 뒤에야 메일에 물어 로그인 전인 창과 가른다
async function missingEnd(cfg, opts, browser, jar, missing, stood, why) {
  if (!('domino' in stood) && !opts.ecmTab && why.ecm !== FOLLOW.LOGIN) return EXIT.ECM_HANDOFF;
  const changed = [];
  const alive = await loginAlive(cfg, missing, stood, why, jar, changed);
  if (changed.length) await putCookies(browser, changed);
  return alive === null ? null : alive ? EXIT.ECM_HANDOFF : EXIT.NOT_LOGGED_IN;
}

// 앱 하나의 상태 — STOOD 섰다 · LOST 로그인이 안 됐다(domino) · SILENT 서버가 답이 없어 모른다(domino) · TAB 탭으로도 안 섰다(ecm) · UNKNOWN 까닭을 모른다. ecm 은 그 밖에 따라가다
// 멈춘 까닭(FOLLOW 의 글자)을 상태로 든다
const APP_STATE = { STOOD: 'stood', LOST: 'lost', SILENT: 'silent', TAB: 'tab', UNKNOWN: '?' };

// 꼭 서야 하는 앱마다의 상태를 가린다 — 안 받은 앱은 없다
function appStates(needed, stood, ecmWhy, ecmTab) {
  const states = {};
  if (needed.includes('domino')) states.domino = stood.domino ? APP_STATE.STOOD : stood.domino === null ? APP_STATE.SILENT : APP_STATE.LOST;
  if (needed.includes('ecm')) states.ecm = stood.ecm ? APP_STATE.STOOD : ecmTab ? APP_STATE.TAB : ecmWhy || APP_STATE.UNKNOWN;
  return states;
}

// 앱마다 섰나를 한 줄씩 알린다 — 꼭 서야 하는 앱만, APPS 의 차례로
function sayApps(states) {
  if (states.domino) say(`${label.domino} — ${states.domino === APP_STATE.STOOD ? '섰다' : states.domino === APP_STATE.SILENT ? '서버가 답하지 않았다' : '로그인이 안 됐다'}`);
  if (states.ecm) say(`ECM — ${states.ecm === APP_STATE.STOOD ? '섰다' : `못 받았다(${states.ecm === APP_STATE.TAB ? '탭으로도 안 섰다' : states.ecm})`}`);
}

// 붙은 Edge 를 알린다
const sayAttached = (version, port) => say(`Edge ${version} 에 붙었다(127.0.0.1:${port})`);

// 남긴 쿠키의 수를 알린다
const sayKept = count => say(`쿠키 ${count} 개를 남겼다`);

// 안 선 끝 상태의 까닭과 「다음」 — ECM 의 말은 그 앱의 상태(appStates)로 고른다
function notStood(end, missing, ecmState) {
  if (end === EXIT.ECM_HANDOFF) {
    const word = ecmState === APP_STATE.TAB ? '탭으로도 안 섰다' : HANDOFF_WORD[ecmState] || ecmState;
    return `붙었지만 ECM 세션을 조용히 못 받았다(${word}) — 로그인 화면에는 안 닿았다. 다시 로그인할 일이 아니다. 다음: ` +
      (ecmState === APP_STATE.TAB ? '멈추고 이 말을 사람에게 그대로 전한다' : '스킬 ep-login 의 입구(login.sh ecm)가 Edge 에 탭 하나를 잠깐 열어 받는다');
  }
  return `붙었지만 ${missing.map(a => label[a]).join(' · ')} 로그인이 안 됐다. 다음: 스킬 ep-login 의 입구(login.sh)가 그 Edge 에 로그인 탭을 연다`;
}

// --ecm-tab — 뒤쪽 탭 하나로 SSO 넘김 주소를 거치고, 선 것을 보면 그 탭을 닫는다
async function ecmTab(cfg, browser, jar) {
  const { targetId } = await browser.call('Target.createTarget', { url: ecmStart(cfg), background: true });
  try {
    const deadline = Date.now() + cfg.passMs;
    while (Date.now() < deadline) {
      await sleep(POLL_MS);
      const fresh = await edgeCookies(browser);
      if (await ecmStands(cfg, fresh, [])) { jar.splice(0, jar.length, ...fresh); return true; }
    }
    return false;
  } finally {
    sayTabLeft(await closeTab(browser, targetId, ecmStart(cfg)));
  }
}

// 탭을 닫고 정말 사라질 때까지 본다 — 넘김 도중(리다이렉트 · 폼 제출)에 닫은 탭은 닫기의 답이 온 뒤에도 잠시 남는다.
// 시한 안에 안 사라지면 한 번 더 닫는다. 내는 것: 닫혔으면 '' · 아니면 남은 탭의 주소(마지막으로 본 주소 — 못 봤으면 연 주소 url).
// ⚠ 「닫혔다」는 답이 온 탭 목록에 그 탭이 없을 때만이다 — 목록 물음이 지면(바쁜 PC 에서 CDP 부름이 시한에 진다) 닫혔나를 모르는 것이라 남은
// 것으로 낸다. 그것을 「없다」로 읽으면 사람의 Edge 에 넘김 탭이 알림 없이 남는다
async function closeTab(browser, targetId, url) {
  let last = url;
  // 그 탭이 아직 있나 — true · false(목록에 없다) · null(물음이 졌다)
  const alive = async () => {
    const got = await browser.call('Target.getTargets').catch(() => null);
    if (!got) return null;
    const tab = got.targetInfos.find(t => t.targetId === targetId);
    if (tab) last = tab.url;
    return Boolean(tab);
  };
  for (let round = 0; round < CLOSE_ROUNDS; round++) {
    await browser.call('Target.closeTarget', { targetId }).catch(() => {});
    const deadline = Date.now() + CLOSE_MS;
    while (Date.now() < deadline) {
      if (await alive() === false) return '';
      await sleep(CLOSE_POLL_MS);
    }
  }
  return await alive() === false ? '' : last;
}

// 넘김에 쓴 탭이 끝내 남았으면 알린다 — 사람이 그 탭을 닫는다
function sayTabLeft(url) {
  if (url) say(`⚠ 넘김에 쓴 탭이 안 닫혔다 — Edge 에서 그 탭을 닫아 주세요: ${url}`);
}

async function main(argv) {
  needNode();
  const cfg = settings();
  const opts = parseArgs(argv);
  const file = sessionFile(opts.file);
  const needed = opts.apps.length ? [...new Set(opts.apps)] : ['domino'];
  if (cfg.mailbox) listUrl(cfg);                     // 준 메일함 주소가 틀리면 붙기 전에 1
  return attach(cfg, opts, file, needed);
}

if (require.main === module) {
  main(process.argv.slice(2)).then(code => process.exit(code), error => {
    console.error(error.message);
    const end = () => process.exit(error instanceof Exit ? error.code : EXIT.TOOL);
    if (error.jar && process.send) process.send({ jar: error.jar }, end);   // 입구에만 — 쿠키는 디스크 · 표준 출력에 안 남긴다
    else end();
  });
}

// 남길 쿠키의 자 — 검사(check_session.js)가 표로 잰다 · 평소 Edge 쿠키로 못 선 까닭 줄의 머리 — 입구가 경과로 낸다 · 평소 Edge 쿠키 통의 자와 쿠키 꼴 옮기기 — 포트 창에 빌려 주는 손이 쓴다
module.exports = { keep, ORDINARY_FELL, ordinaryStanding, jarStands, dropStaleEcm, fromCdp, toCdp };
