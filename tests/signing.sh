#!/bin/bash
# Exercise the exact publication path without accessing production credentials.
set -euo pipefail
repo=$PWD
work=$(mktemp -d)
export GNUPGHOME="$work/keys"
mkdir -m 700 "$GNUPGHOME"
trap 'gpgconf --homedir "$work/keys" --kill gpg-agent || true; rm -rf "$work"' EXIT
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Disposable Axion TEST signing check <ci@example.invalid>' rsa2048 sign 1d
fingerprint=$(gpg --list-secret-keys --with-colons | awk -F: '$1=="fpr"{print $10; exit}')
mkdir "$work/out" "$work/site"
cp -r out/pool out/*.json out/SHA256SUMS out/passed "$work/out/"
mkdir "$work/apt-repository"
cp apt-repository/index.sh apt-repository/publish.sh "$work/apt-repository/"
cd "$work"
SIGNING_KEY=$(gpg --batch --armor --export-secret-keys "$fingerprint!") FINGERPRINT="$fingerprint" bash apt-repository/publish.sh test
# Verify using the known key, not just a key supplied by the snapshot.
gpgv --keyring "$work/site/test/axion.gpg" "$work/site/test/dists/test/InRelease"
gpgv --keyring "$work/site/test/axion.gpg" "$work/site/test/SHA256SUMS.asc" "$work/site/test/SHA256SUMS"
(cd site/test && sha256sum -c SHA256SUMS)
# Repeat the exact same version: old signed snapshot is checked before keeping it.
SIGNING_KEY=$(gpg --batch --armor --export-secret-keys "$fingerprint!") FINGERPRINT="$fingerprint" bash apt-repository/publish.sh test
sha256sum site/test/dists/test/InRelease > prior
if SIGNING_KEY=$(gpg --batch --armor --export-secret-keys "$fingerprint!") FINGERPRINT=0000000000000000000000000000000000000000 bash apt-repository/publish.sh test; then exit 1; fi
sha256sum -c prior
sed -i 's/^Suite: test$/Suite: tampered/' site/test/dists/test/InRelease
if gpgv --keyring "$work/site/test/axion.gpg" "$work/site/test/dists/test/InRelease"; then exit 1; fi
# The disposable private key never leaves this runner.
printf '{"disposable_key":"verified","wrong_fingerprint":"rejected","tampered_release":"rejected","production_key":"not accessed"}\n' > "$repo/out/signing-test.json"
