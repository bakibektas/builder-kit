---
name: full-audit
description: Audit a project across relevant areas before a handoff, release, or major delivery. Use for a requested project-wide audit or when preparing a broad review of work and its supporting evidence.
roles: on-request
---

# Full audit

1. Establish the project, snapshot or revision, intended audience, delivery milestone, and scope. Keep the audited inputs read-only. Use checks that leave those inputs intact, or run checks with side effects on an isolated copy. Save the report separately where the project and request allow.
2. Choose a few review areas that fit the project's size and risks. Consider handoff records and open decisions, outputs against primary sources, data integrity and privacy, method and reproducibility, code and tooling, and the delivered user experience. For each area, identify what to inspect and what would count as a failure. Use independent reviews when authorized, available, and useful, with bounded access and a common evidence format. Follow the protocol's `Reviewer` model selection for those reviews.
3. Record each finding with its impact, affected audience or workflow, source location, verification status, and a proposed response when warranted. Compare a deliverable with what actually shipped, ran, or was sent when that version is available. Verify what each passing check exercised, including whether it read any inputs. Keep sensitive evidence in its authorized location and use a minimal reference in the report.
4. Merge duplicates and recheck the findings with the greatest consequences, including plausible claims with thin or conflicting evidence. Show which ones are verified and which remain uncertain. Rank findings by impact and whether they block the milestone.
5. Deliver the scope, checks run, material coverage gaps, and prioritized findings. If decisions are needed, state each question, why it matters, and the viable options. Distinguish those choices from routine corrections and observations. Apply corrections as a distinct step only when covered by the user's existing task scope.
