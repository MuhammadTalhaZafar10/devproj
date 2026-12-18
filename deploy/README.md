# Deploying to AWS EC2

One `t3.small` (Ubuntu 24.04, 16 GB gp3, 2 GB swap) runs the same `docker compose up -d --build` stack.
The scripts need the AWS CLI v2 (already on your PATH) and credentials in the environment. They were written
without live AWS access, so run them step by step the first time and read their output.

    export AWS_ACCESS_KEY_ID=...          # from your AWS account / Learner Lab
    export AWS_SECRET_ACCESS_KEY=...
    export AWS_SESSION_TOKEN=...          # only for temporary credentials (Learner Lab)
    export AWS_REGION=us-east-1           # optional, this is the default (the 2026-12-18 deployment used ap-southeast-2)

    ./deploy/ec2_provision.sh             # key pair, security group, instance; prints id and public IP
    ./deploy/ec2_deploy.sh <public-ip>    # clone, write .env, docker compose up -d --build, check URLs
    ./deploy/ec2_deploy.sh <public-ip> develop    # deploy another branch (default: main)
    ./deploy/ec2_teardown.sh              # terminate the instance, delete security group and key pair

## What each script does

* `ec2_provision.sh`: creates key pair `bdg2-capstone` (private key saved to `deploy/bdg2-key.pem`, mode 600,
  gitignored), security group `bdg2-capstone-sg` allowing inbound 22 (only your current public IP when it can
  be determined, otherwise 0.0.0.0/0 with a warning), 80 and 443, and one instance tagged `Name=bdg2-capstone`.
  The AMI comes from the public SSM parameter for Ubuntu 24.04 amd64. User data installs Docker Engine and the
  Compose plugin from Docker's apt repository and adds 2 GB swap. Result: `deploy/ec2_state.env`.
  Rerunning finds the existing key pair, group and instance by name and creates no duplicates.
* `ec2_deploy.sh <ip> [branch]`: waits for the first-boot install (2 to 4 minutes), clones or updates
  `https://github.com/MuhammadTalhaZafar10/devproj.git` in `~/devproj`, writes `.env` (with
  `CORS_ORIGINS=http://<ip>,http://localhost` and `WEB_CONCURRENCY=1`), runs `docker compose up -d --build`
  (the first build takes several minutes on a t3.small), waits for the three containers to be healthy and then
  requests `/`, `/api/health` and `/api/buildings?per_page=1` through the public IP from this machine.
* `ec2_teardown.sh`: terminates the instance, deletes the security group and key pair and the local key/state files.

## Requirements on the repository

The branch you deploy must contain everything the build copies: `dataset/buildings_catalog.json` (mounted into
the PHP container), `backend/models/cls_model.joblib` and `cls_schema.json`, the three `reports/*.json` files,
`backend-php/` and `frontend/`. Commit and push them before deploying.

## Cost and cleanup

A running `t3.small` costs a few cents per hour. Run `./deploy/ec2_teardown.sh` when you are done.
Port 443 is open in the security group, but the stack serves plain HTTP on port 80 only.
