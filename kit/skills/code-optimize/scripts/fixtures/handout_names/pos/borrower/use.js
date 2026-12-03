// 표본 — lender 의 표에 없는 JS 파일에서 이름을 실어 간다.
const { secret } = require("../lender/scripts/lend.js");

module.exports = { reveal: () => secret };
