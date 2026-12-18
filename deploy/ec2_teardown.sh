#!/usr/bin/env bash
# Remove everything ec2_provision.sh created: instance, security group, key pair (and the local key/state files).
#   ./deploy/ec2_teardown.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="bdg2-capstone"
export AWS_REGION="${AWS_REGION:-us-east-1}"
if [ -f "$HERE/ec2_state.env" ]; then
  # shellcheck disable=SC1091
  . "$HERE/ec2_state.env"
fi
export AWS_REGION AWS_DEFAULT_REGION="$AWS_REGION" AWS_PAGER=""
echo "Region: $AWS_REGION"

# Instances are found by tag, so this also works when the state file is gone.
IDS="$(aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=$NAME" "Name=instance-state-name,Values=pending,running,stopping,stopped" \
  --query 'Reservations[].Instances[].InstanceId' --output text)"
if [ -n "$IDS" ]; then
  echo "Terminating: $IDS"
  # shellcheck disable=SC2086
  aws ec2 terminate-instances --instance-ids $IDS >/dev/null
  # shellcheck disable=SC2086
  aws ec2 wait instance-terminated --instance-ids $IDS
else
  echo "No instance tagged $NAME."
fi

SG_ID="$(aws ec2 describe-security-groups --filters "Name=group-name,Values=${NAME}-sg" \
  --query 'SecurityGroups[0].GroupId' --output text)"
if [ "$SG_ID" != "None" ]; then
  echo "Deleting security group $SG_ID"
  for _ in $(seq 1 12); do
    aws ec2 delete-security-group --group-id "$SG_ID" 2>/dev/null && break
    sleep 5   # the network interface can take a moment to detach
  done
  if aws ec2 describe-security-groups --group-ids "$SG_ID" >/dev/null 2>&1; then
    echo "Security group $SG_ID is still in use; delete it later in the console." >&2
  fi
fi

if aws ec2 describe-key-pairs --key-names "$NAME" >/dev/null 2>&1; then
  echo "Deleting key pair $NAME"
  aws ec2 delete-key-pair --key-name "$NAME"
fi

rm -f "$HERE/bdg2-key.pem" "$HERE/ec2_state.env"
echo "Teardown complete."
