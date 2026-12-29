#!/bin/bash
# Run only on a trusted workstation logged into GitHub as the repository owner.
set -euo pipefail
repo=ManiMaran420/Axion-LuCI-AppStore
[[ $# == 1 ]] || { echo 'Usage: provision-test-signing.sh --create | FULL_PRIMARY_FINGERPRINT' >&2; exit 2; }
command -v gh >/dev/null
command -v gpg >/dev/null
gh auth status --hostname github.com >/dev/null
if [[ $1 == --create ]]; then
    # Never silently replace a published signing key. Keep private backup on owner device.
    secret_names=$(gh secret list --repo "$repo")
    if grep -q '^AXION_TEST_SIGNING_KEY[[:space:]]' <<< "$secret_names"; then
        echo 'A TEST signing secret already exists; use reviewed key rotation.' >&2; exit 1
    fi
    printf 'Create a dedicated, one-year TEST signing key on this trusted workstation?\n'
    read -r -p 'Type CREATE TEST KEY to authorize: ' confirm
    [[ "$confirm" == 'CREATE TEST KEY' ]]
    umask 077
    export GNUPGHOME="$HOME/.local/share/axion-test-signing"
    mkdir -p "$(dirname "$GNUPGHOME")"
    mkdir -m 700 "$GNUPGHOME" # refuse an existing directory
    gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Axion OS TEST APT <axion-test@users.noreply.github.com>' rsa3072 sign 1y
    fingerprint=$(gpg --list-secret-keys --with-colons | awk -F: '$1=="sec"{primary=1; next} $1=="fpr" && primary {print $10; primary=0}')
    echo "Keep the dedicated key directory protected and backed up: $GNUPGHOME"
else
    fingerprint=$1
fi
[[ "$fingerprint" =~ ^[0-9A-F]{40,64}$ ]] || { echo 'Full uppercase primary fingerprint required' >&2; exit 2; }
keys=$(gpg --list-secret-keys --with-colons "$fingerprint" | awk -F: '$1=="sec"{primary=1; next} $1=="fpr" && primary {print $10; primary=0}')
[[ "$keys" == "$fingerprint" ]] || { echo 'Dedicated signing primary not found' >&2; exit 1; }
# Prove the key can sign unattended before upload. No key material printed.
work=$(mktemp -d);trap 'rm -rf "$work"' EXIT
printf 'Axion TEST signing verification\n' > "$work/probe"
gpg --batch --pinentry-mode loopback --passphrase '' --local-user "$fingerprint!" --detach-sign "$work/probe"
gpg --batch --export "$fingerprint" > "$work/public.gpg"
gpgv --keyring "$work/public.gpg" "$work/probe.sig" "$work/probe"
echo "Configure the dedicated TEST signing key for $repo. Public fingerprint: $fingerprint"
read -r -p 'Type the full fingerprint again to authorize secret upload: ' confirm
[[ "$confirm" == "$fingerprint" ]]
gpg --batch --pinentry-mode loopback --passphrase '' --armor --export-secret-keys "$fingerprint!" | gh secret set AXION_TEST_SIGNING_KEY --repo "$repo"
gh variable set AXION_TEST_FINGERPRINT --repo "$repo" --body "$fingerprint"
echo 'TEST secret and fingerprint configured. Re-run the ARM64 workflow and verify the signed publication state.'
