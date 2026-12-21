// 사람의 평소 Edge(디버깅 포트 없음)에서 앞 탭의 주소에 글자 하나가 든 창이 몇인가를 묻는 문 — 아무것도 안 열고 안 누른다. 다른 스킬의
// 손(메일 손이 임시메일의 편집 화면을 포트 창에서 다루기 전)이 ep_session.ordinary_fronts 를 거쳐 부른다. 보는 것은 눈(ordinary_edge.ps1)의
// tabs 한 번이다 — 사람의 탭 주소 · 제목은 눈 밖으로 안 나오고 수만 온다.
//
// 부르는 꼴:
//     node ordinary_front.js <글자>
// 내는 것 — 표준 출력에 JSON 한 줄 {"browsers":브라우저 프로세스 수,"windows":창 수,"addressed":앞 탭의 주소창을 읽은 창 수,
//   "holding":그 가운데 앞 탭 주소에 그 글자가 든 창 수}(대소문자를 안 가린다) · 종료 0. 못 봤으면(눈이 안 선다 · 시한) 종료 1 과 표준 오류의 까닭.
// 환경변수 — EP_ORDINARY_PROFILE(볼 Edge 의 프로필 — 검사의 대역)
'use strict';
const { edgeEye, ordinaryProfile } = require('./ordinary_logon.js');
const { PLACES } = require('./ep_places.js');

async function fronts(text) {
  const eye = edgeEye({ EP_ORDINARY_PROFILE: ordinaryProfile(), EP_TAB_ADDRESS_HAS: text, EP_EYE_LOOK_S: String(PLACES.eye_look_s) });
  try {
    const tabs = await eye.tabs();
    if (!tabs) throw new Error(`평소 Edge 를 보는 눈이 답을 못 냈다 — ${eye.why()}`);
    return { browsers: tabs.browsers, windows: tabs.windows, addressed: tabs.addressed, holding: tabs.holding };
  } finally {
    eye.close();
  }
}

if (require.main === module) {
  const text = process.argv[2] || '';
  if (!text) { console.error('꼴: node ordinary_front.js <글자>'); process.exit(1); }
  fronts(text).then(got => { console.log(JSON.stringify(got)); process.exit(0); },
    error => { console.error(error.message); process.exit(1); });
}
