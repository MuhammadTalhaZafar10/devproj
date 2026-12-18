#!/usr/bin/env bash
# Provision one Ubuntu 24.04 t3.small EC2 instance for the BDG2 stack (AWS CLI v2, credentials from the environment).
#   export AWS_ACCESS_KEY_ID=... AWS_SECRET_ACCESS_KEY=... [AWS_SESSION_TOKEN=...] [AWS_REGION=us-east-1]
#   ./deploy/ec2_provision.sh
# Safe to rerun: everything is looked up by the Name tag / name "bdg2-capstone" first.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="bdg2-capstone"
SG_NAME="bdg2-capstone-sg"
KEY_NAME="bdg2-capstone"
KEY_FILE="$HERE/bdg2-key.pem"
STATE_FILE="$HERE/ec2_state.env"
INSTANCE_TYPE="t3.small"
export AWS_REGION="${AWS_REGION:-us-east-1}"
export AWS_DEFAULT_REGION="$AWS_REGION"
export AWS_PAGER=""

command -v aws >/dev/null || { echo "aws CLI v2 not found in PATH" >&2; exit 1; }
aws sts get-caller-identity --query Account --output text >/dev/null \
  || { echo "AWS credentials are missing or invalid (set AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY)" >&2; exit 1; }
echo "Region: $AWS_REGION"

# --- 1. Reuse an existing instance if there is one -------------------------------------------------
INSTANCE_ID="$(aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=$NAME" "Name=instance-state-name,Values=pending,running,stopping,stopped" \
  --query 'Reservations[].Instances[].InstanceId | [0]' --output text)"
[ "$INSTANCE_ID" = "None" ] && INSTANCE_ID=""

# --- 2. Key pair ----------------------------------------------------------------------------------
if aws ec2 describe-key-pairs --key-names "$KEY_NAME" >/dev/null 2>&1; then
  if [ ! -f "$KEY_FILE" ]; then
    echo "Key pair '$KEY_NAME' exists in AWS but $KEY_FILE is missing; AWS cannot return the private key again." >&2
    echo "Run deploy/ec2_teardown.sh first, or delete the key pair in the console, then rerun." >&2
    exit 1
  fi
  echo "Key pair '$KEY_NAME' already exists."
else
  echo "Creating key pair '$KEY_NAME' -> $KEY_FILE"
  rm -f "$KEY_FILE"
  ( umask 077; aws ec2 create-key-pair --key-name "$KEY_NAME" --key-type rsa \
      --query KeyMaterial --output text > "$KEY_FILE" )
fi
chmod 600 "$KEY_FILE"

# --- 3. Security group: inbound 22 (your IP), 80, 443 only -----------------------------------------
VPC_ID="$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)"
[ "$VPC_ID" != "None" ] || { echo "No default VPC in $AWS_REGION; create one or pick another region." >&2; exit 1; }

SG_ID="$(aws ec2 describe-security-groups \
  --filters "Name=group-name,Values=$SG_NAME" "Name=vpc-id,Values=$VPC_ID" \
  --query 'SecurityGroups[0].GroupId' --output text)"
if [ "$SG_ID" = "None" ]; then
  SG_ID="$(aws ec2 create-security-group --group-name "$SG_NAME" --vpc-id "$VPC_ID" \
    --description "BDG2 capstone: SSH, HTTP, HTTPS" --query GroupId --output text)"
  echo "Created security group $SG_ID"
else
  echo "Security group $SG_ID already exists."
fi

MY_IP="$(curl -fsS --max-time 8 https://checkip.amazonaws.com 2>/dev/null | tr -d '[:space:]' || true)"
if [[ "$MY_IP" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]]; then
  SSH_CIDR="$MY_IP/32"
else
  SSH_CIDR="0.0.0.0/0"
  echo "WARNING: could not determine your public IP; SSH (port 22) is open to the whole internet (0.0.0.0/0)." >&2
fi

# authorize_ingress PORT CIDR: ignore the "already exists" error so reruns are harmless
authorize_ingress() {
  local out
  if ! out="$(aws ec2 authorize-security-group-ingress --group-id "$SG_ID" \
        --protocol tcp --port "$1" --cidr "$2" 2>&1)"; then
    case "$out" in
      *InvalidPermission.Duplicate*) ;;
      *) echo "$out" >&2; exit 1 ;;
    esac
  fi
}
authorize_ingress 22 "$SSH_CIDR"
authorize_ingress 80 0.0.0.0/0
authorize_ingress 443 0.0.0.0/0
echo "Inbound rules: 22 from $SSH_CIDR, 80 and 443 from anywhere."

# --- 4. Launch ------------------------------------------------------------------------------------
if [ -n "$INSTANCE_ID" ]; then
  echo "Instance $INSTANCE_ID already exists; not launching another."
  aws ec2 start-instances --instance-ids "$INSTANCE_ID" >/dev/null 2>&1 || true
else
  AMI_ID="$(aws ssm get-parameter \
    --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
    --query Parameter.Value --output text)"
  echo "Ubuntu 24.04 AMI: $AMI_ID"

  USER_DATA="$(mktemp)"
  trap 'rm -f "$USER_DATA"' EXIT
  cat > "$USER_DATA" <<'USERDATA'
#!/bin/bash
# Runs once as root on first boot (cloud-init). Progress is logged to /var/log/bdg2-bootstrap.log.
set -euxo pipefail
exec > >(tee -a /var/log/bdg2-bootstrap.log) 2>&1

# 2 GB swap: the Angular build is memory hungry and the instance has 2 GB of RAM.
if [ ! -f /swapfile ]; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# Docker Engine + Compose plugin from Docker's apt repository.
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl git
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
usermod -aG docker ubuntu

# The deploy script waits for this marker.
touch /var/lib/bdg2-ready
USERDATA

  INSTANCE_ID="$(aws ec2 run-instances \
    --image-id "$AMI_ID" --instance-type "$INSTANCE_TYPE" \
    --key-name "$KEY_NAME" --security-group-ids "$SG_ID" \
    --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=16,VolumeType=gp3,DeleteOnTermination=true}' \
    --metadata-options 'HttpTokens=required,HttpEndpoint=enabled' \
    --user-data "file://$USER_DATA" \
    --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$NAME}]" \
                         "ResourceType=volume,Tags=[{Key=Name,Value=$NAME}]" \
    --query 'Instances[0].InstanceId' --output text)"
  echo "Launched $INSTANCE_ID"
fi

echo "Waiting for the instance to reach the running state..."
aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
PUBLIC_IP="$(aws ec2 describe-instances --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)"
[ "$PUBLIC_IP" != "None" ] || { echo "The instance has no public IP." >&2; exit 1; }

cat > "$STATE_FILE" <<STATE
AWS_REGION=$AWS_REGION
INSTANCE_ID=$INSTANCE_ID
PUBLIC_IP=$PUBLIC_IP
SECURITY_GROUP_ID=$SG_ID
KEY_NAME=$KEY_NAME
KEY_FILE=$KEY_FILE
STATE

echo
echo "Instance id : $INSTANCE_ID"
echo "Public IP   : $PUBLIC_IP"
echo "State saved : $STATE_FILE"
echo "Docker installs on first boot (about 2 to 4 minutes). Next:  ./deploy/ec2_deploy.sh $PUBLIC_IP"
