// 사람의 평소 Edge 가 디스크에 남긴 쿠키 가운데 회사 것만 골라 푼다 — 어느 프로필을 보나, 떠내기를 몇 초 기다리나, 못 읽은 까닭 여섯 갈래가 여기 있고, 잠긴 파일을 떠내고 열쇠를 푸는 것은 `ordinary_jar.ps1`, 그 쿠키로 앱이 서나는
// `edge_session.js` 가 본다. 평소 Edge 에 포트를 열지 않고, 창을 띄우거나 로그인하지 않는다. 쿠키 값은 이 프로세스 메모리에만 있고, 떠낸 저장소 사본은 판 안에서 지운다.
//
// 내는 것
//   ordinaryJar(cfg, profile) — 회사 도메인(cfg.domain) 아래와 로그인 화면 호스트(cfg.loginHosts — SSO 넘김이 실어 보낸다) 쿠키의 배열(Playwright 저장 상태의 쿠키 꼴). 못 읽으면 JarError(why) 를 던진다
//   edgeUserData() — 쿠키를 떠낼 사람의 평소 Edge 사용자 데이터 폴더. EP_ORDINARY_JAR 를 주면 그 폴더, 없으면 EP_ORDINARY_PROFILE(평소 Edge 대신 볼
//     프로필 — 입구 · 눈이 함께 읽는다), 그것도 없으면 사람의 평소 Edge. 둘을 가르는 까닭: 검사는 눈이 볼 대역 프로필(로그인해 둔 진짜 Edge)과
//     쿠키를 읽을 프로필을 따로 준다 — 하나로 묶이면 평소 쿠키 길을 안 재는 판정도 대역의 로그인 쿠키로 서 버린다
//   JarError · JAR_WHY — 못 읽은 까닭(닫힌 여섯): no-profile · copy · dpapi · key-form · cipher-form · read(이 Node 에 node:sqlite 가 없다 · 저장소 ·
//     값을 못 풀었다 — 받는 손은 어느 까닭이든 포트 Edge 로 떨어진다)
//
// 걸음: 떠내기와 키 풀기는 ordinary_jar.ps1 이 한 번에 한다(그 머리말). 여기는 사본을 node:sqlite 로 읽고 값을 AES-256-GCM 으로 푼다.
// 값의 꼴 — 'v10' 세 바이트 · 논스 12 바이트 · 암호문 · 태그 16 바이트. 저장소 판(meta.version)이 24 이상이면 푼 값의 앞 32 바이트(호스트의
// SHA-256)를 뗀다. 'v10' 이 아닌 값(앱 전용 암호 'v20' 따위)은 못 푸는 꼴이라 cipher-form 으로 멈춘다 — 일부만 실은 통은 앱이 반쯤 서는 판을 낳는다.
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { execFileSync } = require('child_process');
const { env } = require('./ep_places.js');

const SCRIPT = path.join(__dirname, 'ordinary_jar.ps1');
const COPY_MS = 60000;               // 떠내기 한 번의 시한 — 스냅샷을 만들고 지우는 것까지 몇 초면 끝난다
const CIPHER_V10 = 'v10';            // DPAPI 로 감싼 키로 푸는 값의 머리
const NONCE_BYTES = 12, TAG_BYTES = 16;
const HOST_HASH_BYTES = 32, HOST_HASH_FROM = 24;   // 저장소 판이 이만큼 되면 푼 값 앞에 호스트의 SHA-256 이 붙는다
const EPOCH_1601_S = 11644473600;    // 쿠키 저장소의 때(1601 년부터의 마이크로초)를 유닉스 초로 옮기는 차
const SAME_SITE = { 0: 'None', 1: 'Lax', 2: 'Strict' };   // 그 밖(-1 지정 없음)은 Lax — Chromium 의 기본값

const JAR_WHY = { NO_PROFILE: 'no-profile', COPY: 'copy', DPAPI: 'dpapi', KEY_FORM: 'key-form', CIPHER_FORM: 'cipher-form', READ: 'read' };
class JarError extends Error {
  constructor(why, said) { super(said); this.why = why; }
}

const edgeUserData = () => path.resolve(env('EP_ORDINARY_JAR', '') || env('EP_ORDINARY_PROFILE', '') ||
  path.join(process.env.LOCALAPPDATA || '', 'Microsoft', 'Edge', 'User Data'));

// 저장소를 떠내고 키를 받는다 — 내는 것: { key: Buffer, copied } · 못 하면 JarError
function copyOut(profile, out) {
  let text;
  try {
    text = execFileSync('powershell', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT, profile, out],
      { encoding: 'utf8', timeout: COPY_MS, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
  } catch (error) {
    text = String(error.stdout || '');
    const said = text.trim().split(/\r?\n/).pop() || '';
    try { const j = JSON.parse(said); throw new JarError(j.why || JAR_WHY.COPY, j.said || said); } catch (e) {
      if (e instanceof JarError) throw e;
      throw new JarError(JAR_WHY.COPY, `떠내는 손이 졌다: ${String(error.stderr || error.message).trim().slice(-300)}`);
    }
  }
  let got;
  try { got = JSON.parse(text.trim().split(/\r?\n/).pop()); } catch { throw new JarError(JAR_WHY.COPY, `떠내는 손의 답이 꼴이 아니다: ${text.trim().slice(-200)}`); }
  return { key: Buffer.from(got.key, 'base64'), copied: got.copied };
}

// 값 하나를 푼다 — 'v10' 이 아니면 cipher-form
function decrypt(key, blob, hostKey, version) {
  if (blob.subarray(0, CIPHER_V10.length).toString('latin1') !== CIPHER_V10) {
    throw new JarError(JAR_WHY.CIPHER_FORM, `쿠키 값의 암호 꼴이 ${CIPHER_V10} 가 아니다(${blob.subarray(0, 3).toString('latin1')})`);
  }
  const nonce = blob.subarray(CIPHER_V10.length, CIPHER_V10.length + NONCE_BYTES);
  const body = blob.subarray(CIPHER_V10.length + NONCE_BYTES, blob.length - TAG_BYTES);
  const decipher = crypto.createDecipheriv('aes-256-gcm', key, nonce);
  decipher.setAuthTag(blob.subarray(blob.length - TAG_BYTES));
  let plain = Buffer.concat([decipher.update(body), decipher.final()]);
  if (version >= HOST_HASH_FROM) plain = plain.subarray(HOST_HASH_BYTES);
  return plain.toString('utf8');
}

// 저장소 사본에서 그 호스트들(과 그 아래) 줄만 읽어 푼다 — 남의 사이트 쿠키는 풀지 않는다
function readStore(file, key, hosts) {
  const { DatabaseSync } = require('node:sqlite');
  const db = new DatabaseSync(file, { readOnly: true });
  try {
    const version = Number((db.prepare("SELECT value FROM meta WHERE key = 'version'").get() || {}).value || 0);
    const where = hosts.map(() => 'host_key = ? OR host_key = ? OR host_key LIKE ?').join(' OR ');
    const query = db.prepare('SELECT host_key, name, value, encrypted_value, path, expires_utc, has_expires, is_secure, is_httponly, samesite ' +
      `FROM cookies WHERE ${where}`);
    query.setReadBigInts(true);      // 때(1601 년부터의 마이크로초)가 JS 숫자를 넘는다 — 안 그러면 읽기가 던진다
    const rows = query.all(...hosts.flatMap(h => [h, '.' + h, '%.' + h]));
    return rows.map(r => {
      const blob = Buffer.from(r.encrypted_value || []);
      const expires = r.has_expires ? Number(r.expires_utc / 1000n) / 1e3 - EPOCH_1601_S : -1;
      return { name: r.name, value: blob.length ? decrypt(key, blob, r.host_key, version) : r.value, domain: r.host_key, path: r.path || '/',
        expires, httpOnly: Boolean(r.is_httponly), secure: Boolean(r.is_secure), sameSite: SAME_SITE[Number(r.samesite)] || 'Lax' };
    }).filter(c => !(c.expires > 0 && c.expires < Date.now() / 1000));
  } finally {
    db.close();
  }
}

// 평소 Edge 의 회사 쿠키 통 — 떠내고 · 읽고 · 사본을 지운다. 못 읽으면 JarError
function ordinaryJar(cfg, profile = edgeUserData()) {
  if (!fs.existsSync(profile)) throw new JarError(JAR_WHY.NO_PROFILE, `평소 Edge 프로필이 없다: ${profile}`);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ep-jar-'));
  try {
    const { key } = copyOut(profile, path.join(dir, 'Cookies'));
    // 읽기 · 풀기의 고장(node:sqlite 가 없는 Node 22 초판 · 깨진 사본 · 태그가 안 맞는 값)은 다 못 읽은 것이다 — 받는 손이 포트 Edge 로 가야 한다
    try { return readStore(path.join(dir, 'Cookies'), key, [...new Set([cfg.domain, ...cfg.loginHosts])]); } catch (error) {
      if (error instanceof JarError) throw error;
      throw new JarError(JAR_WHY.READ, `쿠키 저장소를 못 읽었다: ${error.message}`);
    }
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

module.exports = { ordinaryJar, edgeUserData, JarError, JAR_WHY };
