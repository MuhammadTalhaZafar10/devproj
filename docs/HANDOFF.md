# Handoff note (saved 2026-12-18, about 10:35 PKT, laptop battery low)

Deadline: 2026-12-18 15:00 PKT. Requirements: latestreq.pdf (5 modules).

Done and on main: backend-php (61 PHPUnit tests, PHPStan level 8), frontend pages + ESLint
(57 unit tests), dataset/, compose.yaml (3 services, bdg2-net, v1.0.0 + latest tags), .env.example,
ml-service/, four path-filtered workflows + integration-e2e gate (all green on main, runs
50232612581 backend, 50232612631 frontend, 50232612670 integration), ansible/ + playbook_run.log,
deploy/ scripts (never run), paper/ in IEEE journal format with verified references, README.

Left:
1. AWS EC2 (Module 4): needs AWS access keys. Then: `AWS_ACCESS_KEY_ID=.. AWS_SECRET_ACCESS_KEY=..
   bash deploy/ec2_provision.sh`, `bash deploy/ec2_deploy.sh <ip>`, screenshots
   docs/evidence/aws_live_app.png and aws_security_group.png, fill README section 5, set GitHub
   secrets EC2_HOST / EC2_USER / EC2_SSH_KEY for the gated deploy job.
2. Paper: the section "System Architecture, DevOps Pipeline & Reproducibility" was being written
   in paper/main.tex (branch wip/save-point may hold a half-edited file; check it compiles).
   AWS facts go into the \ifawsdeployed macros.
3. README: CI screenshots docs/evidence/ci_backend.png, ci_frontend.png, ci_integration_e2e.png,
   actions_overview.png (take from the run pages above).
4. Independent review against latestreq.pdf, then final merge to main.

Paused, not graded: beat-the-paper experiment. Resume with
`OMP_NUM_THREADS=1 .venv/bin/python -m backend.scripts.run_cls_improve2` (checkpointed).
