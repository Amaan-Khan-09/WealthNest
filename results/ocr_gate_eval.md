# OCR / VLM Verification Gate Benchmark (144 perturbed extractions from 24 held-out ledgers)

| Metric | Unchecked OCR | OCR + Validation Gate | OCR + Bounded Recovery + Gate |
|---|---|---|---|
| Wrong extractions silently imported | 120/120 | **0/120** | **0/120** |
| Exact & ready without human review | 24/144 | 24/144 | **46/144** |
| Single OCR-confusable tokens auto-repaired safely | 0/24 | 0/24 | **22/24** |
