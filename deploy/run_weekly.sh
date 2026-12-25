#!/bin/sh
# Run inside a customer-approved network. Supply secrets from approved credential storage.
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p reports/runs
python3 src/shardpilot.py --collect --output "reports/runs/$(date -u +%Y%m%dT%H%M%SZ)"
