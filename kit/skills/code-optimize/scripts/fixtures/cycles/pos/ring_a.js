// 표본 — ring_b.js 를 싣고, ring_b.js 도 이것을 싣는다.
const { second } = require("./ring_b.js");

function first() {
    return second() + 1;
}

module.exports = { first };
