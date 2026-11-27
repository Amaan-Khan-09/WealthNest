# Phone run sheet: finish the app audit (about 20 minutes). NOT YET RUN.

Synthetic files only. Never link a real account or upload a real statement. Blur names, phone and account numbers.
Note the clock time when you start and stop; report only time you really spent.

| # | Minutes | Do | Capture (screenshot) | Write down |
|---|---|---|---|---|
| 1 | 2 | Investment tab: find the "being parsed" line or what replaced it; tap the refresh icon, then the line | what opens, or the tab as it is | which files it was, if you know |
| 2 | 5 | Download `1_clean_statement.pdf` and `3_missing_row_caught.pdf` (links below). Bank Accounts → + → Add via statement import → Import Bank statement | the screen **before** choosing a file | accepted formats, size, password text |
| 3 | 3 | Choose `3_missing_row_caught.pdf` | every screen until a result or 2 minutes pass | exact words; how long it took |
| 4 | 3 | Look for the result: transactions, balance, errors, review, retry, delete | the row dated 22 May (STREAMBOX) and any total | did it say anything about the missing salary? |
| 5 | 2 | Import `1_clean_statement.pdf` the same way | result | same or different feedback? |
| 6 | 4 | WealthGPT: ask "What is my net worth?", "What did I spend last month?", "How much tax will I save if I move an FD of 5 lakh into a debt fund?" | each answer | does it invent numbers, cite your data, or say it does not know? |
| 7 | 1 | Anything that confused you, felt slow, or made you want to return | | in your own words |

Download links:
- https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/samples/1_clean_statement.pdf
- https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/samples/3_missing_row_caught.pdf

`3_missing_row_caught.pdf` changed in the newest commits: **push first**, or the link serves the old file. It prints 26 transactions;
a ₹1,43,554.84 credit dated 21 May is deliberately missing.

If the app rejects a file or is blocked, capture the exact message and stop that step. One run shows what happened once: report it as
that, with the file name, and make no claim about how the app parses statements in general.

Send the screenshots and notes back; slide 2, the form observations and the demo framing get updated from them.
