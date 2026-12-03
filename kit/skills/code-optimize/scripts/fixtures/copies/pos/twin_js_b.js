// 표본 — twin_js_a.js 와 같은 몸을 든다.
function summarize(rows) {
    let total = 0;
    const kinds = {};
    let worst = null;
    for (const row of rows) {
        total += row.count;
        kinds[row.kind] = (kinds[row.kind] || 0) + row.count;
        if (worst === null || row.count > worst.count) {
            worst = row;
        }
    }
    return { total, kinds, worst };
}

module.exports = { summarize };
