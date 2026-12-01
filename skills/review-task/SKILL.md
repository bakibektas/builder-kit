---
name: review-task
description: Review a finished Builder task before it is marked done. Checks every Accept line, writes the findings in the journal under the task's title, sets the Review line, and sends failures back. Use whenever work on a task looks finished.
roles: orchestrator
---

# review-task

No task is done before a passed review. Run this as the orchestrator when the work on a task
meets its `Accept:` lines as far as you can tell.

1. **Mark it ready for review.** In `docs/STATUS.md`, set the task's status to `review`
   and its line to `Review: requested`.
2. **Pick the reviewer.** Where the host can start helpers and the `Helpers` preference
   allows them, run the **start-helper** skill with `Role: reviewer`, so someone other than
   the author checks the work. Otherwise review it yourself, and say in your reply that it
   was a self-review.
3. **Check every Accept line.** Read or run what proves each one: the file, the test, the
   command. A claim in a report is not proof. The user saying the work looks good is
   evidence for the review, not the review itself.
4. **Write the findings in the journal.** Prepend an entry of its own to
   `docs/JOURNAL.md`, apart from the session's entry, in this form:

   ```
   ### <date>: Review: <task title>, <reviewer codename>
   - **Task:** <plan> / <task title>, <reviewer codename> (reviewer)
   - **Result:** passed
   - **Findings:**
     - <Accept line>: met, <evidence: the file, the check run, what it showed>
   ```

   One finding per Accept line, `met` or `not met`. The result is `passed` only when every
   line is met; otherwise `failed`.
5. **Set the Review line** to `Review: passed by <codename>, <date>` or
   `Review: failed by <codename>, <date>`. A reviewer helper makes these two changes
   itself; check that it did.
6. **Then close or send back.** After a passed review, mark the task done. After a failed
   one, set it back to `doing` with the findings as its next step, and fix them yourself or
   send them back to the helper with the **start-helper** skill and a brief that lists the
   findings.
