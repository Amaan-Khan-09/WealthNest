# Local-LLM failure taxonomy (`qwen3:4b`, 7/12 planned files)

| File | Rows (truth/LLM) | Dates OK | Amounts OK | Missed/Extra | LLM correct? | Held by checks |
|---|---|---|---|---|---|---|
| `A_clean_9002` | 35 / 35 | 35/35 | 29/35 | 0 / 0 | **no** | balance_break, both_directions, reconcile |
| `C_clean_9502` | 20 / 20 | 20/20 | 20/20 | 0 / 0 | yes | none (READY) |
| `E_clean_5000` | 32 / 32 | 32/32 | 25/32 | 0 / 0 | **no** | balance_break, reconcile |
| `F_clean_6002` | 29 / 28 | 28/29 | 28/29 | 1 / 0 | **no** | balance_break, reconcile |
| `G_clean_7002` | 53 / 53 | 48/53 | 48/53 | 5 / 5 | **no** | reconcile |
| `H_clean_8002` | 53 / 53 | 53/53 | 33/53 | 0 / 0 | **no** | balance_break, unanchored |
| `A_wide_amounts_9003` | 54 / 54 | 54/54 | 42/54 | 0 / 0 | **no** | balance_break, reconcile |

## Checks triggered across the 6 wrong LLM outputs
- `balance_break`: 5 file(s)
- `reconcile`: 5 file(s)
- `both_directions`: 1 file(s)
- `unanchored`: 1 file(s)

## Can bounded recovery salvage LLM hallucinations?
- LLM + `validate()` + `recover()`: **1/7** ready & exact, **0/7** silently wrong (0% false acceptance; non-OCR numeric hallucinations stay held).

## Concrete error examples from saved outputs
- `A_clean_9002`: LLM got 29/35 amounts (missed 0, extra 0); held by `balance_break, both_directions, reconcile`.
- `E_clean_5000`: LLM got 25/32 amounts (missed 0, extra 0); held by `balance_break, reconcile`.
- `F_clean_6002`: LLM got 28/29 amounts (missed 1, extra 0); held by `balance_break, reconcile`.

Total wrong amount cells: 51 of 276; wrong date cells: 6 of 276; missed/extra rows: 6/5.
