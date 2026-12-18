# Ansible: monitoring tools in every container

`install_monitoring.yml` installs and verifies `curl`, `htop` and `ps` (package `procps`) in all three running
application containers (`bdg2-frontend`, `bdg2-php`, `bdg2-ml`) in one execution.

* `inventory.ini` lists the containers in the group `app_containers` and connects with the
  `community.docker.docker` plugin (`docker exec`), as `root`.
* Two of the images contain no Python, so the playbook uses `gather_facts: false` and the `raw` module only.
  The shell picks `apt-get` (Debian: PHP and ML images) or `apk` (Alpine: nginx image).
* Idempotent: a `command -v` pre-check lists the missing tools; the install task runs only when something is
  missing, so a second run reports `changed=0`.
* Verification: each tool is run (`curl --version`, `htop --version`, `ps`) and the output is asserted.

## Run

Prerequisites: the stack is up (`docker compose up -d --build` in the repository root) and Ansible with the
`community.docker` collection is installed (`ansible-galaxy collection install community.docker`).

    cd ansible
    ../.venv/bin/ansible-playbook install_monitoring.yml     # first run: installs (changed)
    ../.venv/bin/ansible-playbook install_monitoring.yml     # second run: changed=0 everywhere

`ansible-playbook` alone works if Ansible is on your PATH. `ansible.cfg` in this folder selects the inventory,
so run the commands from inside `ansible/` (or pass `-i ansible/inventory.ini`).

Check connectivity first with: `../.venv/bin/ansible app_containers -m ansible.builtin.raw -a "id"`

`playbook_run.log` holds the captured terminal output of the first and second run.

Note: the packages are installed into the containers' writable layer. If a container is recreated
(`docker compose up --force-recreate`, a rebuild), run the playbook again.
