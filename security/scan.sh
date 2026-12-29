#!/bin/bash
# Scan the dependency inventory captured on the real ARM64 CI system.
set -euo pipefail
[[ $(dpkg --print-architecture) == arm64 && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
: "${RUNNER_TEMP:?}" 
[[ -f "$RUNNER_TEMP/axion-security-root/var/lib/dpkg/status" && -f out/dependency-inventory.json ]]
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
version=0.77.0
asset="trivy_${version}_Linux-ARM64.tar.gz"
# SHA256 from the immutable official GitHub release v0.77.0 asset metadata.
curl --fail --location --retry 3 --connect-timeout 15 --max-time 180 "https://github.com/aquasecurity/trivy/releases/download/v${version}/${asset}" -o "$work/$asset"
printf '%s  %s\n' fd74c0251b136a68532f1cdbe38c3a52c2da1b4f11b0b81f643babfbc36ca595 "$work/$asset" | sha256sum --strict -c -
tar -xzf "$work/$asset" -C "$work" trivy
"$work/trivy" --version
# The database is refreshed on every run. Do not ignore unfixed high or critical issues.
"$work/trivy" rootfs --cache-dir "$work/cache" --timeout 10m --scanners vuln --pkg-types os --list-all-pkgs --format json --output out/vulnerability-report.json "$RUNNER_TEMP/axion-security-root"
python3 security/gate.py
