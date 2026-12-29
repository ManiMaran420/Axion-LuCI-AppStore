# Distribution

The default branch contains development tooling. The distribution branch holds reports and, when provisioned, signed APT snapshots. Run the ARM64 workflow manually or let the daily schedule run at 03:17 UTC. The six full-history Git checkouts use blob filtering. Each report records commit IDs, metadata changes and commit subjects matching security keywords. This is a review queue, not comprehensive CVE detection.

TEST publication needs the repository secret AXION_TEST_SIGNING_KEY (armored dedicated unattended GPG private key) and repository variable AXION_TEST_FINGERPRINT (full primary fingerprint). Use a dedicated signing primary. Protect changes to workflows, restrict signing access, and verify fingerprints independently. Never paste secrets into chat or source. CI uses a separate disposable key for loopback APT tests and removes its trust files from the uploaded artifact. Absent release credentials, only prereleases and the dashboard are updated.

After signing is configured and the fingerprint verified, install the public key from the distribution branch at test/axion.gpg into /etc/apt/keyrings/axion-test.gpg. The APT source line is

```text
deb [arch=arm64 signed-by=/etc/apt/keyrings/axion-test.gpg] https://raw.githubusercontent.com/ManiMaran420/Axion-LuCI-AppStore/distribution/test test main
```

Run `sudo apt update` and `sudo apt install axion-appstore`. Refresh APT and update axion-appstore to refresh the bundled discovery catalogue. Previous indexed versions of a port can be selected in the UI. Retained versions require compatible dependencies. The broker refuses plans that change other packages. Resolve dependency changes separately via APT. Do not disable signature checks.

## MAIN gate

Configure independent AXION_MAIN_SIGNING_KEY and AXION_MAIN_FINGERPRINT in a reviewer-protected axion-main environment. After physical validation, compatibility review, security review and regression checks, record the exact distribution commit and review URL in manifests/main-approved.txt by reviewed change. Dispatch Reviewed MAIN packages with those values. Only the reviewed TEST SBOM set is added. Neither workflow produces OS firmware.

## Scope of verification

The package SBOM lists Axion artifacts, not every transitive system dependency. Provenance records the run, project revision, source pins and package hashes. Kernel inventory is advisory. No guarantee of bit-identical rebuilds. The two JavaScript ports use existing ARM64 system interpreters. There is no source compiler for arbitrary OpenWrt C programs. Pending changes are retried on each complete run. The two established ports must both pass before any new release.
