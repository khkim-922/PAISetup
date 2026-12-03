// 표본 — 단위 alpha 의 JS 가 단위 beta 의 모듈을 싣는다.
const { shared } = require("../beta/beta_util.js");

module.exports = { twice: () => shared() * 2 };
