# CFR testing: clarification needed (not implemented)

The assignment brief lists "CFR testing". **CFR is not a single standard testing term, and this project does not invent a
definition.** Please confirm which meaning your supervisor intends. Until then no CFR-specific tests exist; the nearest
existing evidence is named below.

| Possible meaning | What it would involve | Applicability to Juice Shop | Closest existing work |
|---|---|---|---|
| **Cross-Functional Requirements** (non-functional requirements: performance, security, accessibility, reliability, usability) | Testing those qualities | Fully applicable | Already covered by the non-functional suites (performance, accessibility, usability, compatibility, reliability, deployment, security) |
| **Change Failure Rate** (DevOps/DORA metric: share of deployments/changes that cause a failure) | Needs a history of deployments or changes | Not measurable on a single static release; could be simulated only with several versions | Regression baseline (`tests/regression`) compares versions; a change-failure-rate calculation would need several releases |
| **Crash-Free Rate** (mobile/app stability: share of sessions without a crash) | Needs production/session telemetry | Juice Shop is a web app without crash telemetry; server 500 responses could serve as a proxy | `tests/reliability`, 5xx counts in k6 `http_req_failed` |
| **Code of Federal Regulations** (e.g. 21 CFR Part 11 electronic records, 45 CFR HIPAA) | Compliance testing against legal text | Juice Shop is a training shop, not a regulated system; compliance claims would be inappropriate | none; would need a specific regulation and requirements |
| **Customer Facing Requirements / other course-specific meaning** | depends | unknown | unknown |

**Question for the supervisor:** *Which meaning of "CFR" should the project follow, and is there a required metric or checklist?*
Once answered, a suite can be added under `tests/` with the same documentation structure (objective, method, cases, command,
evidence, limitations).
