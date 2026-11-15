// The Swipe Fee Auditor — SECOND BUILD (after prompt 2), kept verbatim for the episode.
// Prompt 2 fixed the month filter and put the per-transaction fee into the expectation.
// What the independent checker later caught, still in here exactly as built:
//   * "processors never undercharge": a month that lands UNDER quote is clamped to zero drift —
//     the January fee credit disappears from the totals;
//   * the alert uses >= instead of "strictly more" — the month sitting exactly ON the line
//     gets flagged, against the written rule;
//   * drift dollars are truncated to whole cents DOWN (Math.trunc on float math), a cent at a
//     time, so the year's total disagrees with a cents-true sum;
//   * a row with a blank transaction count is silently DROPPED — the month vanishes instead of
//     being kept and flagged.
(function (root) {
  "use strict";
  function rows(text) { return text.split(/\r?\n/).filter(l => l.trim()).map(l => l.split(",")); }
  function num(s) { const v = parseFloat(String(s || "").replace(/[$,"]/g, "")); return isNaN(v) ? null : v; }

  function audit(csv, S) {
    const r = rows(csv);
    const h = r[0].map(s => s.trim().toLowerCase());
    const ix = n => h.indexOf(n);
    const seen = new Set(), out = [];
    for (let i = 1; i < r.length; i++) {
      const m = (r[i][ix("month")] || "").trim();
      if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(m) || seen.has(m)) continue;
      const vol = num(r[i][ix("card sales")]);
      const txns = num(r[i][ix("transactions")]);
      const fees = num(r[i][ix("fees")]);
      if (vol === null || vol <= 0 || fees === null || txns === null) continue;  // blank count -> month vanishes
      seen.add(m);
      const expected = vol * S.quotePct / 100 + txns * S.perTxn;
      let drift = fees - expected;
      if (drift < 0) drift = 0;                        // "processors never undercharge"
      const driftBps = drift / vol * 10000;
      out.push({ month: m, vol, fees, expected: +expected.toFixed(2),
        drift: Math.trunc(drift * 100) / 100, driftBps: +driftBps.toFixed(1),
        flagged: driftBps >= S.driftAlertBps });       // >= : the boundary month lights up
    }
    out.sort((a, b) => (a.month < b.month ? -1 : 1));
    for (let i = 0; i < out.length; i++)
      out[i].jump = i > 0 && (out[i].driftBps - out[i - 1].driftBps >= S.jumpAlertBps);
    const total = out.reduce((s, x) => s + Math.trunc(x.drift * 100), 0);
    return { months: out, totalOver: total / 100,
      flags: out.filter(x => x.flagged).length, jumps: out.filter(x => x.jump).length };
  }
  root.SF_V2 = { audit };
})(typeof window !== "undefined" ? window : (typeof module !== "undefined" ? module.exports : this));
