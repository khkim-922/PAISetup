// 표본 — 겹겹이 꺾이는 함수 하나.
function sortOut(rows, limit) {
    const out = [];
    for (const row of rows) {
        if (row.kind === "a") {
            for (const part of row.parts) {
                if (part.size > limit) {
                    if (part.flag && !part.skip) {
                        out.push(part);
                    } else if (part.flag || part.keep) {
                        continue;
                    }
                } else if (part.size === limit) {
                    while (part.size > 0) {
                        if (part.size % 2 === 0 && part.even) {
                            break;
                        }
                        part.size -= 1;
                    }
                }
            }
        } else if (row.kind === "b") {
            if (row.size > limit || row.force) {
                out.push(row);
            }
        }
    }
    return out;
}

module.exports = { sortOut };
