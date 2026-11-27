# Five-person hands-on test of the review card (about 30 minutes in total). NOT YET RUN.

Why: every review result so far comes from scripts. Real people may copy figures from the screen. Synthetic files only.

## Prepare
```
python -m bench.make_user_test          # writes user_test/
streamlit run app/streamlit_app.py
```
Give each person the app, one task statement at a time, and (tasks A and B) the matching `user_test/task_X_bank_record.html`, open in
a second window. Task C has **no record**. Do not tell them what is wrong or what to do. Ask them to think aloud.

Say only: "Upload this statement. If you can safely get it ready, do. If not, leave it. Use the bank record if you have one."
Rotate the task order between people.

## Record, one row per person per task
| Person | Task | Outcome (scorer) | Seconds from upload to done | Looked at the record for "just before"? (yes / copied screen / n.a.) | Words they stumbled on |
|---|---|---|---|---|---|
| P1 | A | | | | |

Score a task: download the JSON from the app's **Export** tab, then `python -m bench.make_user_test --score A statement.json`.
If they left it held there is nothing to import; write "held".

Right outcomes: A and B = ready and correct. C = held.

## Report honestly
Counts with denominators ("3 of 5 finished task A correctly"), median seconds, and every "READY AND WRONG". Five people show
problems; they do not measure a rate. Use no names; get each person's agreement. Add results to slide 6 only after running it.
