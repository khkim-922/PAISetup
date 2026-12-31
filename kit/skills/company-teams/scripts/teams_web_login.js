// 두고 쓰는 프로필이 웹 Teams 에 들어가나 본다 — 일의 shown 이 참이면 사람이 로그인할 창으로 띄워 들어갈 때까지 기다린다. 부르는 쪽은 teams_web.py 의 let_in 하나다.
//
// 받는 것(표준 입력, JSON): url 웹 Teams 주소 · profile 두고 쓰는 프로필 폴더 · shown · seconds 기다릴 끝
// 내는 것(표준 출력, 한 줄에 JSON 하나): {edge: pid} · {open: true} · 끝에 {in, login, why} — in 방 목록이 섰다, login 로그인을 묻는 화면에 서 있다
'use strict';
const { ready, session, finish } = require('./teams_web_page.js');

const OPEN_SECONDS = 20;      // Edge 가 뜨고 첫 화면이 열리기까지

const work = async (page, job) => { await ready(page, job.seconds); return { in: true, login: false, why: '' }; };

finish(session(job => job.seconds + OPEN_SECONDS, () => ({}), work), e => ({ in: false, why: e.message }));
