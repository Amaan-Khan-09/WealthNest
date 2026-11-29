# Real-World Format Stress Suite (24 synthetic PDFs across M1-M4)

| Metric | Baseline (no checks) | `full_fixed` |
|---|---|---|
| Clean edge-case docs ready & exact rows | — | **16/16** |
| Tampered docs silently imported | 8/8 | **0/8** |
| Tampered docs caught / held | 0/8 | **8/8** |
