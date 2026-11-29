# Independent-Format Blind Evaluation (10 HTML/CSS PDFs via PyMuPDF Story, non-ReportLab)

| Arm | Exact financial docs | Problem docs caught | Silently imported wrong | Review rate |
|---|---|---|---|---|
| `baseline` | 8/10 | 0/4 | **4/4** | 0% |
| `validated` | 8/10 | 4/4 | **0/4** | 40% |
| `full` | 4/10 | 6/6 | **0/6** | 60% |
| `full_fixed` | 10/10 | 2/2 | **0/2** | 20% |

## Per-document breakdown (`full` vs `full_fixed`)

| Case | Category | `full` exact? · status | `full_fixed` exact? · status |
|---|---|---|---|
| `ind_01_sbi_classic` | clean | no · `NEEDS_REVIEW` | yes · `READY` |
| `ind_02_hdfc_box` | clean | no · `NEEDS_REVIEW` | yes · `READY` |
| `ind_03_icici_drcr` | clean | yes · `READY` | yes · `READY` |
| `ind_04_axis_multipage` | clean | yes · `READY` | yes · `READY` |
| `ind_05_kotak_suffix` | clean | yes · `READY` | yes · `READY` |
| `ind_06_psu_no_hdr_nobal` | clean | yes · `READY` | yes · `READY` |
| `ind_07_corporate_od` | overdraft | no · `NEEDS_REVIEW` | yes · `READY` |
| `ind_08_defective_tamper` | src_amount_tamper | no · `NEEDS_REVIEW` | yes · `NEEDS_REVIEW` |
| `ind_09_defective_missing` | src_missing_row | no · `NEEDS_REVIEW` | yes · `NEEDS_REVIEW` |
| `ind_10_two_line_hdr_minus` | clean | no · `NEEDS_REVIEW` | yes · `READY_AUTOFIXED` |
