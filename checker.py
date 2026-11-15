#!/usr/bin/env python3
"""Independent second implementation of the Swipe Fee Auditor's rules (shares no code with the
tool). Reads statements.csv, prints a JSON report in the same shape as engine.js's audit().
All money in integer cents; rates in deci-bps; divisions via half-up integer arithmetic."""
import csv, io, json, re, sys

DEF = {"quotePctCp": 260, "perTxnC": 10, "driftAlertBps": 10, "jumpAlertBps": 15}
MONEY = re.compile(r"^\s*\$?\s*(-?)([0-9][0-9,]*)(?:\.([0-9]{1,2}))?\s*$")
WHOLE = re.compile(r"^\s*([0-9][0-9,]*)\s*$")
MONTH = re.compile(r"^\s*([0-9]{4})-(0[1-9]|1[0-2])\s*$")


def half_up_div(a, b):
    return (2 * a + b) // (2 * b)


def s_half_up_div(a, b):
    return (-1 if a < 0 else 1) * half_up_div(abs(a), b)


def cents(s, allow_neg):
    m = MONEY.match(s or "")
    if not m:
        return None
    if m.group(1) == "-" and not allow_neg:
        return "NEG"
    frac = m.group(3) or ""
    f = int(frac) * 10 if len(frac) == 1 else (int(frac) if frac else 0)
    v = int(m.group(2).replace(",", "")) * 100 + f
    return -v if m.group(1) == "-" else v


def whole(s):
    m = WHOLE.match(s or "")
    if not m:
        return None
    return int(m.group(1).replace(",", ""))


def audit(csv_text, settings=None):
    S = dict(DEF)
    S.update(settings or {})
    all_rows = [r for r in csv.reader(io.StringIO(csv_text)) if len(r) > 1 or (r and r[0].strip())]
    h = [c.strip().lower() for c in all_rows[0]]
    ix = {n: h.index(n) for n in h}
    kept = {}
    refused = []
    rows_in = 0
    for ln, row in enumerate(all_rows[1:], start=2):
        rows_in += 1
        g = lambda n: (row[ix[n]] if ix[n] < len(row) else "").strip()
        raw_month = g("month")
        mm = MONTH.match(raw_month)
        if not mm:
            refused.append({"line": ln, "month": raw_month or "(blank)", "reason": "month unreadable — use YYYY-MM"}); continue
        month = mm.group(1) + "-" + mm.group(2)
        if month in kept:
            refused.append({"line": ln, "month": month, "reason": "duplicate month — the first row was kept"}); continue
        vol = cents(g("card sales"), True)
        if vol is None or vol == "NEG":
            refused.append({"line": ln, "month": month, "reason": "card sales unreadable: “" + g("card sales") + "”"}); continue
        if vol <= 0:
            refused.append({"line": ln, "month": month, "reason": "no card sales that month — nothing to rate"}); continue
        raw_tx = g("transactions")
        txns = None
        if raw_tx != "":
            txns = whole(raw_tx)
            if txns is None or txns < 1:
                refused.append({"line": ln, "month": month, "reason": "transaction count unreadable: “" + raw_tx + "”"}); continue
        fees = cents(g("fees"), True)
        if fees is None or fees == "NEG":
            refused.append({"line": ln, "month": month, "reason": "fees unreadable: “" + g("fees") + "”"}); continue
        if fees < 0:
            refused.append({"line": ln, "month": month, "reason": "negative fees — check the statement"}); continue
        kept[month] = {"month": month, "volume_c": vol, "txns": txns, "fees_c": fees}
    rows = [kept[m] for m in sorted(kept)]
    for R in rows:
        R["expected_c"] = half_up_div(R["volume_c"] * S["quotePctCp"], 10000) + (0 if R["txns"] is None else R["txns"] * S["perTxnC"])
        R["drift_c"] = R["fees_c"] - R["expected_c"]
        R["eff_dbps"] = half_up_div(R["fees_c"] * 100000, R["volume_c"])
        R["exp_dbps"] = half_up_div(R["expected_c"] * 100000, R["volume_c"])
        R["drift_dbps"] = R["eff_dbps"] - R["exp_dbps"]
        R["tags"] = []
        if R["txns"] is None:
            R["tags"].append("NOCOUNT")
        if R["drift_dbps"] > S["driftAlertBps"] * 10:
            R["tags"].append("DRIFT")
    for i in range(1, len(rows)):
        if rows[i]["drift_dbps"] - rows[i - 1]["drift_dbps"] > S["jumpAlertBps"] * 10:
            rows[i]["tags"].append("JUMP")

    totals = {"volume_c": sum(r["volume_c"] for r in rows), "fees_c": sum(r["fees_c"] for r in rows),
              "expected_c": sum(r["expected_c"] for r in rows)}
    totals["drift_c"] = totals["fees_c"] - totals["expected_c"]
    totals["overQuote_c"] = sum(max(r["drift_c"], 0) for r in rows)
    totals["underQuote_c"] = sum(max(-r["drift_c"], 0) for r in rows)
    totals["eff_dbps"] = half_up_div(totals["fees_c"] * 100000, totals["volume_c"]) if rows else 0
    totals["exp_dbps"] = half_up_div(totals["expected_c"] * 100000, totals["volume_c"]) if rows else 0

    n3 = min(3, len(rows))
    avg = lambda arr: s_half_up_div(sum(r["eff_dbps"] for r in arr), len(arr)) if arr else 0
    creep = {"first_dbps": avg(rows[:n3]), "last_dbps": avg(rows[len(rows) - n3:] if rows else [])}
    creep["creep_dbps"] = creep["last_dbps"] - creep["first_dbps"]

    worst = None
    for r in rows:
        if worst is None or r["drift_c"] > worst["drift_c"]:
            worst = r
    biggest = None
    for i in range(1, len(rows)):
        step = rows[i]["drift_dbps"] - rows[i - 1]["drift_dbps"]
        if biggest is None or step > biggest["step_dbps"]:
            biggest = {"month": rows[i]["month"], "step_dbps": step}
    run_rate = rows[-1]["drift_c"] * 12 if rows else 0

    counts = {"rowsIn": rows_in, "kept": len(rows), "refused": len(refused),
              "nocount": sum(1 for r in rows if "NOCOUNT" in r["tags"]),
              "driftFlags": sum(1 for r in rows if "DRIFT" in r["tags"]),
              "jumpFlags": sum(1 for r in rows if "JUMP" in r["tags"])}
    rows_tie = counts["rowsIn"] == counts["kept"] + counts["refused"]
    drift_tie = totals["drift_c"] == sum(r["drift_c"] for r in rows)
    split_tie = totals["overQuote_c"] - totals["underQuote_c"] == totals["drift_c"]
    refused_share = s_half_up_div(len(refused) * 1000, rows_in) if rows_in else 0
    trusted = rows_tie and drift_tie and split_tie and refused_share <= 300
    banner = ""
    if not trusted:
        banner = "DO NOT TRUST THIS AUDIT — " + ("the row buckets do not tie." if not rows_tie
            else "the drift totals do not tie." if not drift_tie
            else "the over/under split does not tie." if not split_tie
            else "too many rows refused (%.1f%% \u2014 more than 30%%). Fix the paste and run it again." % (refused_share / 10))
    return {"settings": S, "counts": counts, "totals": totals, "creep": creep,
            "worstMonth": worst["month"] if worst else None,
            "biggestJump": biggest, "runRate_c": run_rate,
            "rows": [{k: r[k] for k in ("month", "volume_c", "txns", "fees_c", "expected_c",
                                        "drift_c", "eff_dbps", "exp_dbps", "drift_dbps", "tags")} for r in rows],
            "refused": refused,
            "recon": {"rowsTie": rows_tie, "driftTie": drift_tie, "splitTie": split_tie,
                      "refusedShare_tenths": refused_share, "trusted": trusted, "banner": banner}}


if __name__ == "__main__":
    text = open(sys.argv[1]).read()
    st = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
    print(json.dumps(audit(text, st), indent=1))
