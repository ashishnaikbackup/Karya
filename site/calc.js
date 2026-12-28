// Pure functions, shared by the pages and the tests.
const Calc = {
  marksNeeded(internal, passTotal, endMax) {
    const need = Math.max(0, Math.ceil(passTotal - internal));
    return { need, possible: need <= endMax };
  },
  attendance(attended, total, target) {
    const pct = total ? (attended / total) * 100 : 0;
    const t = target / 100;
    if (pct >= target) return { pct, canMiss: Math.floor(attended / t - total + 1e-9), mustAttend: 0 };
    const mustAttend = t >= 1 ? Infinity : Math.ceil((t * total - attended) / (1 - t) - 1e-9);
    return { pct, canMiss: 0, mustAttend };
  },
  cgpa(rows) { // rows: [[sgpa, credits], ...]
    const credits = rows.reduce((s, r) => s + r[1], 0);
    return credits ? rows.reduce((s, r) => s + r[0] * r[1], 0) / credits : 0;
  },
  plan(topics, days) {
    const out = Array.from({ length: Math.min(days, topics.length) }, () => []);
    topics.forEach((t, i) => out[Math.floor((i * out.length) / topics.length)].push(t));
    return out;
  },
};
if (typeof module !== "undefined") module.exports = Calc;
