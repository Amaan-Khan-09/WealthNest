# Local-LLM comparison: protocol

Written 26 Nov 2026 **after one development trial and before the held-out run**. No held-out file had been sent to a model.

## Question
Where would a language model add value for statement extraction, and does the checking layer work on a model's output?

## Setup (fixed)
- Model: `qwen3:4b` (Q4_K_M) in Ollama, on a laptop CPU (Intel i5-1334U, 16 GB). `temperature 0`, `seed 7`, thinking off, constrained JSON.
- Prompt and schema: `llm/extract_llm.py` (the prompt's SHA-256 is stored with every raw output). One request per page, with column-aligned page text.
- Descriptions are not requested, so this arm is scored on dates, debit/credit, balances, opening and closing only.

## Subset (deterministic)
The lowest-seed held-out fixture for each cell of layouts A, C, E, F, G, H × categories `clean`, `wide_amounts` (up to 12 documents). All six clean files run first, then the wide-amount files.
Both categories are valid, unaltered statements, so every error is the reader's.

## Measures
1. Documents fully correct: model alone vs the locked full pipeline (arm `full`) on the same files.
2. Model + the same checks (`validate`): of the model's wrong documents, how many are held; of its correct documents, how many are held.
3. Rows correct for date and amount; rows missed and extra; seconds per document.

No prompt or code change after seeing held-out outputs. If the run is interrupted, only completed documents are reported, with the count.

## Development trial (the only tuning data)
`fixtures/dev/A_clean_1000.pdf`: qwen3:4b returned 44 of 45 rows, 36 amounts exactly right, 457 s; the checks held it. A trial of `llama3.2:latest`
on the same file was stopped without finishing after a much longer run, so it was not used.

## What actually happened (added after the run)
The run was **stopped after 7 of 12 files** for time: the first wide-amount file took 1,283 s. The stop did not depend on results.
All six clean files (every layout) and one wide-amount file completed; all seven are reported. Raw outputs: `results/llm_raw/qwen3_4b/`.
Re-score without a model: `python -m llm.run_llm --model qwen3:4b --score`.
