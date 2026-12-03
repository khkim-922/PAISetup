// 표본 — 빈 catch 로 오류를 삼킨다.
function parseOrNull(text) {
    let value = null;
    try {
        value = JSON.parse(text);
    } catch (err) {
    }
    return value;
}

module.exports = { parseOrNull };
