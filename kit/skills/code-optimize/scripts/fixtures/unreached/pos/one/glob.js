// 표본 — 줄 주석 안의 lib/*.js 는 덩어리 주석의 시작이 아니다
function used() { return 1; }
function stranded() { return used(); }
console.log(used());
