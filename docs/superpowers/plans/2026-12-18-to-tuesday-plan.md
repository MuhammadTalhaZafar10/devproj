# Plan to Tuesday 2026-12-22

State on Friday 18 Dec, 20:15: all five capstone modules are on `main`, pipelines green, the
stack is live on AWS EC2 (3.25.146.207, ap-southeast-2). What remains is the work cut for the
Friday deadline. Order is by dependency: long-running and blocking things first.

## Friday evening
1. Resume the round-2 experiment (plan: 2026-12-18-beat-paper-attempt.md). About 2 h of CPU;
   checkpointed. Nothing else heavy runs beside it.
2. Resume the independent review of `origin/main` against latestreq.pdf.
3. Owner: security-group inbound-rules screenshot and the CloudShell output.

## Saturday
4. Verify the experiment's numbers independently (rerun V0 and the winning variant on the
   primary seeds from the saved table; check the claim rule).
5. Paper: add the round-2 attempt to the methods and results, whatever the outcome. If the rule
   "mean exceeds 0.622 by more than one sd" is not met, the text says so.
6. Fix the review findings.
7. Move the Python package into `ml-service/` so the layout matches the PDF exactly; update
   imports, Dockerfile, workflows, tests, docs and the paper's commands. Done after the
   experiment, because the experiment runs from `backend/`.
8. Ansible against the containers on EC2 (run on the instance over SSH from CloudShell).

## Sunday
9. Paper loose ends: Figure 1 wording, application and pipeline screenshots, deploy time,
   the LightGBM page numbers, remove the superseded docs/paper folder.
10. Remove documents that describe the old two-container system; delete merged branches.
11. UI polish; local Playwright run.

## Monday
12. Full review of the manuscript by Opus (every number against the result files, every claim,
    every reference). Apply, rebuild, push, confirm all pipelines green and the live site.

## Tuesday
13. Buffer. After grading: delete the two GitHub tokens, tear down the EC2 instance.

Rules that stay: variants fixed in advance and all reported; no floor area or raw kWh in
features; work goes through feature branches and pull requests; one heavy job at a time.
