// `edge_session.js` 가 끝날 때 내는 종료 값 다섯(섰다 · 도구 고장 · 붙을 Edge 없음 · 로그인 안 됨 · 문서함만 못 받음)의 번호와, Node 가 22 보다 낮으면 멈추는 말을 정한다. 종료 값으로 안 갈리는 판의 말(SAID)도 여기
// 둔다. 파이썬 쪽 사본은 ep_session.py 의 같은 이름 다섯이다.
'use strict';

const EXIT = { OK: 0, TOOL: 1, NO_EDGE: 2, NOT_LOGGED_IN: 3, ECM_HANDOFF: 4 };

// 받는 손이 까닭에 싣고 입구가 그 글로 가리는 네 말 — 종료 값만으로는 안 갈리는 판이다
//   UNANSWERED 메일 서버(남은 파일로 본 판은 꼭 서야 하는 앱의 서버)가 답하지 않아 로그인이 끊겼는지 모른다(종료 1 · 남은 파일이 있으면 2) — 입구는
//     로그인 창을 스스로 안 띄우고, 잠깐 다시 받아 본 뒤 사람이 고르게 한다
//   BORROWED 평소 Edge 의 로그인은 섰는데 ECM 넘김만 못 따라갔다(종료 4) — 입구가 그 로그인을 포트 창에 빌려 주고 탭 갈래(--ecm-tab)를 돈다
//   ECM_SILENT 남은 세션 파일로 메일은 섰는데 문서함 서버만 답이 없다(종료 4) — 입구는 탭도 창도 안 열고 잠깐 다시 받아 본 뒤 그 말로 끝난다
//   UNREAD 평소 Edge 의 쿠키를 못 읽었다(「평소 Edge 쿠키로 못 섰다」 줄에 든다 · 파이썬 거울은 ep_session.UNREAD)
const SAID = { UNANSWERED: '사내 서버가 답하지 않았다', BORROWED: '평소 Edge 의 로그인은 섰는데 ECM 넘김을 못 따라갔다',
  ECM_SILENT: '로그인은 섰고 문서함 서버만 답이 없다', UNREAD: '못 읽었다(' };

// 명령을 멈춘다 — code 가 종료 값, 메시지가 표준 오류에 낼 까닭이다
class Exit extends Error {
  constructor(code, message) { super(message); this.code = code; }
}

// 이 Node 로 두 손이 도나 — 내장 WebSocket · fetch 가 없으면 도구 고장(1)으로 멈춘다
function needNode() {
  if (typeof WebSocket !== 'function' || typeof fetch !== 'function') throw new Exit(EXIT.TOOL, `Node ${process.version} — 22 이상이 든다(내장 WebSocket)`);
}

module.exports = { EXIT, SAID, Exit, needNode };
