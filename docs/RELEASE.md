# Distribution

The default branch contains development tooling. The distribution branch holds reports and, when provisioned, signed APT snapshots. Run the ARM64 workflow manually or let the daily schedule run at 03:17 UTC. The six full-history Git checkouts use blob filtering. Each report records commit IDs, metadata changes and commit subjects matching security keywords. This is a review queue, not comprehensive CVE detection. The ARM64 runner also upgrades the installed runtime dependencies from indexed APT sources on the disposable runner before application checks, then captures the installed Depends/Pre-Depends closure of the tested Axion packages and scans the Ubuntu Noble inventory with the pinned Trivy binary and refreshed vulnerability database. A missing/incomplete scan or a HIGH or CRITICAL finding blocks new package publication. Optional observed services, custom Axion code, firmware and the target kernel are not covered by the vendor-package scan. See [security policy](SECURITY.md).

TEST publication needs the repository secret AXION_TEST_SIGNING_KEY (armored dedicated unattended GPG private key) and repository variable AXION_TEST_FINGERPRINT (full primary fingerprint). Use a dedicated signing primary. Protect changes to workflows, restrict signing access, and verify fingerprints independently. Never paste secrets into chat or source. CI uses a separate disposable key for loopback APT tests and removes its trust files from the uploaded artifact. Absent release credentials, only security-gated prereleases and the dashboard are updated; `release-status.json` explicitly records the missing credentials. A failed signing operation does not replace the previous signed snapshot. To provision a dedicated existing key safely on your own authenticated workstation, run `bash security/provision-test-signing.sh FULL_PRIMARY_FINGERPRINT`. This pipes the key straight to GitHub without putting it into the repository or chat.

After signing is configured and the fingerprint verified, install the public key from the distribution branch at test/axion.gpg into /etc/apt/keyrings/axion-test.gpg. Save the following exact APT source line in `/etc/apt/sources.list.d/axion-test.list` (root-owned, not writable by other users). Only explicitly approved Axion source configurations are accepted by the store.

```text
deb [arch=arm64 signed-by=/etc/apt/keyrings/axion-test.gpg] https://raw.githubusercontent.com/ManiMaran420/Axion-LuCI-AppStore/distribution/test test main
```

Run `sudo apt update` and `sudo apt install axion-appstore`. Refresh APT and update axion-appstore to refresh the bundled discovery catalogue. Previous indexed versions of a port can be selected in the UI; they are historical signed builds, not a fresh security assessment. Retained versions require compatible dependencies. The broker refuses plans that change other packages. Resolve dependency changes separately via APT. Do not disable signature checks.

## MAIN gate

Configure independent AXION_MAIN_SIGNING_KEY and AXION_MAIN_FINGERPRINT in a reviewer-protected axion-main environment. After physical validation, compatibility review, security review and regression checks, record the exact distribution commit and review URL in manifests/main-approved.txt by reviewed change. Dispatch Reviewed MAIN packages with those values. Only the reviewed TEST SBOM set is added. Neither workflow produces OS firmware.

## Scope of verification

The package SBOM lists Axion artifacts, not every transitive system dependency. Provenance records the run, project revision, source pins and package hashes. Kernel inventory is advisory. No guarantee of bit-identical rebuilds. The two JavaScript ports use existing ARM64 system interpreters. There is no source compiler for arbitrary OpenWrt C programs. Pending changes are retried on each complete run. The two established ports must both pass before any new release.
