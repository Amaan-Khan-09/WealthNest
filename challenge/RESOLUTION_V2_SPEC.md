# Neighbour-line check: pre-registration

Written before the code, the new reserved cases, or any run on them. **v1** is the card frozen at `0c9dc79`.

## What informed development (not reserved)
The first reserved set (`results/resolution_reserved.json`): a user who types the balancing figure as "this line's amount is different"
when a line is actually missing got a ready, wrong file in 18 of 21 cases. Those files, and the dev and holdout files, are now development evidence.

## Proposed change (v2)
Arithmetic cannot tell the explanations apart, but the bank record differs in one fact: **what sits immediately before the highlighted line.**
For "amount differs" and "line missing", the card also asks the user to type, from the record, the amount of the transaction just before the
highlighted one. The correction is applied only if that equals the amount of the line before it in the corrected statement. The card does not
reveal the expected value. A mismatch keeps the file held. Line-removal and balance corrections are unchanged.

**Known way round it, stated in advance:** a user who copies the previous line from the on-screen crop instead of the record gets the v1 result.

## Reserved cases
Generated only after v2 is committed: `make_fixture`, layouts A to H (index 0 to 7), seeds `910000 + 100*index + k`, same 13 categories per layout
as the first set (104 files). No code change after generation.

## Measures (same files for previous card `0e820ec`, v1 and v2)
Outcomes per held file: ready and correct / ready and wrong / held. Scripted users act only through the cards.

| User | Behaviour | Prediction for v2 |
|---|---|---|
| Informed | correct explanation, values and neighbour from the record | same as v1 |
| Wrong explanation, reads record | balancing figure under the wrong explanation, neighbour from the record | held (by construction) |
| Wrong explanation, copies screen | same, but copies the neighbour from the crop | wrong, as v1 |
| Amount typo | one digit of the corrected amount wrong | held |
| Neighbour typo | everything right except one digit of the neighbour | held: a new cost of v2 |
| No record | cannot answer | held |

Keep v2 only if informed users lose nothing and the reads-record user's wrong files fall. Report the extra typed field as a cost.
