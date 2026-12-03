// 표본 — ring_a.js 를 싣고, ring_a.js 도 이것을 싣는다.
const ringA = require("./ring_a.js");

function second() {
    return typeof ringA.first === "function" ? 1 : 0;
}

module.exports = { second };
