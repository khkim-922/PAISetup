function tally(items) {
    const out = {}; for (const item of items) { out[item.kind || "other"] = (out[item.kind || "other"] || 0) + (item.count || 1); }
    return Object.entries(out).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}
const api = { tally };
module.exports = api;
