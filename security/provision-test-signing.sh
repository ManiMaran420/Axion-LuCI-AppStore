#!/bin/bash
# Run only on the maintainer's authenticated trusted workstation, not in CI.
set -euo pipefail
repo=ManiMaran420/Axion-LuCI-AppStore
[[ $# == 1 && $1 =~ ^[0-9A-F]{40,64}$ ]] || { echo 'Usage: provision-test-signing.sh FULL_PRIMARY_FINGERPRINT' >&2; exit 2; }
fingerprint=$1
command -v gh >/dev/null
command -v gpg >/dev/null
gh auth status --hostname github.com >/dev/null
keys=$(gpg --list-secret-keys --with-colons "$fingerprint" | awk -F: '$1=="sec"{primary=1; next} $1=="fpr" && primary {print $10; primary=0}')
[[ "$keys" == "$fingerprint" ]] || { echo 'Dedicated signing primary not found' >&2; exit 1; }
# Signing in Actions requires an unattended primary. Ensure a secure backup is
# stored by the owner; do not generate or replace a key without their review.
echo "Configure the existing dedicated TEST signing key for $repo."
read -r -p 'Type the full fingerprint again to authorize secret upload: ' confirm
[[ "$confirm" == "$fingerprint" ]]
gpg --batch --armor --export-secret-keys "$fingerprint!" | gh secret set AXION_TEST_SIGNING_KEY --repo "$repo"
gh variable set AXION_TEST_FINGERPRINT --repo "$repo" --body "$fingerprint"
echo 'TEST secret and fingerprint configured. Re-run the ARM64 workflow and verify the signed publication state.'
