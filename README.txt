THE SWIPE FEE AUDITOR — free giveaway from "Build It With AI" (Episode 31)

The rate you were quoted and the rate you actually pay drift apart quietly, a line item at a
time. This tool takes four numbers a month off your card statements and shows the drift —
in basis points and in dollars — month by month.

WHAT'S IN THIS FOLDER
- Swipe_Fee_Auditor.html ... the tool. One file. Open it in any browser. No internet, no
                             account, nothing you paste leaves your machine.
- sample/statements.csv .... the episode's sample paste (Larkspur Frame & Print — fictional)
- PROMPTS.txt .............. the exact three prompts from the episode, word for word
- checker.py ............... the independent second implementation (Python) used to verify the
                             tool — run: python3 checker.py statements.csv
- auditor_v1_FIRST_BUILD_NOT_THE_TOOL.js ... the first build, kept verbatim, bugs and all
                             (counts the TOTAL row as a month; forgets your per-transaction fee)
- auditor_v2_SECOND_BUILD_NOT_THE_TOOL.js .. the second build, kept verbatim (clamps credit
                             months to zero; flags exactly AT the line; drops a month with a
                             blank transaction count; truncates cents)

HOW TO USE IT ON YOUR OWN STATEMENTS
1. Open Swipe_Fee_Auditor.html. Click "Try the sample business" to see it work.
2. From each monthly statement, copy four numbers into a CSV with columns:
   Month, Card Sales, Transactions, Fees   (Month as YYYY-MM, e.g. 2026-07)
   Drop that file on the page (or paste it under "Or paste it").
3. Type the rate your agreement quotes you (the percentage and the cents per transaction).
4. Read the drift column. Flags mark months past your alert line and month-to-month jumps.
   The page refuses what it cannot read and says why, out loud.

HONEST LIMITS
- It cannot read a PDF statement. You type four numbers a month; a year of statements is about
  ten minutes.
- It shows WHERE your money moved away from your quote. Only your processor can say WHY —
  but that conversation goes differently when you arrive holding a year of basis points.
- It does not know interchange categories, card mix, or whether any single fee is legitimate.
- The sample shop is fictional. Any resemblance is coincidence.

Found a bug? Ask the AI to fix it — and make it prove the fix on the numbers, the way the
episode does, not with reassurance.
