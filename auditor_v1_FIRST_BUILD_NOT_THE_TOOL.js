// The Swipe Fee Auditor — FIRST BUILD (prompt 1), kept verbatim for the episode.
// Its sins, exactly as the naive build made them:
//   * never validates the Month column — the duplicate row, the "2026-13" typo and the TOTAL
//     summary row are all treated as months, so the year is counted twice;
//   * compares fees to the quoted PERCENTAGE alone — the ten cents a transaction is forgotten,
//     so every month reads as an overcharge even when the processor billed the quote exactly;
//   * floats and toFixed, not cents; the "overcharge" is one unweighted average of monthly rates.
(function (root) {
  "use strict";
  function rows(text) { return text.split(/\r?\n/).filter(l => l.trim()).map(l => l.split(",")); }
  function num(s) { const v = parseFloat(String(s || "").replace(/[$,"]/g, "")); return isNaN(v) ? null : v; }

  function audit(csv, quotedPct) {
    const r = rows(csv);
    const h = r[0].map(s => s.trim().toLowerCase());
    const ix = n => h.indexOf(n);
    const months = [];
    let totalOver = 0, sumPct = 0, n = 0;
    for (let i = 1; i < r.length; i++) {
      const vol = num(r[i][ix("card sales")]);
      const fees = num(r[i][ix("fees")]);
      if (vol === null || fees === null || vol === 0) continue;   // silently skipped
      const eff = fees / vol * 100;
      const over = fees - vol * quotedPct / 100;
      totalOver += over; sumPct += eff - quotedPct; n++;
      months.push({ month: (r[i][ix("month")] || "").trim(), eff: +eff.toFixed(2), over: +over.toFixed(2) });
    }
    return {
      months,
      avgOverPct: n ? +(sumPct / n).toFixed(2) : 0,
      totalOver: +totalOver.toFixed(2),
      verdict: "You are overpaying by " + (n ? (sumPct / n).toFixed(2) : "0.00") + "% on average — $" +
        totalOver.toFixed(2) + " this period."
    };
  }
  root.SF_V1 = { audit };
})(typeof window !== "undefined" ? window : (typeof module !== "undefined" ? module.exports : this));
