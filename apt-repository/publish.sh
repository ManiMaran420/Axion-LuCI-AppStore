set -euo pipefail
suite=$1
[[ $suite == test || $suite == main ]]
test -f out/passed
(cd out && sha256sum -c SHA256SUMS)
export GNUPGHOME=$(mktemp -d)
trap 'gpgconf --kill gpg-agent; rm -rf "$GNUPGHOME"' EXIT
printf '%s' "$SIGNING_KEY" | gpg --batch --import
unset SIGNING_KEY
actual=$(gpg --list-secret-keys --with-colons | awk -F: '$1=="fpr"{print $10;exit}')
[[ -n "$actual" && "$actual" == "$FINGERPRINT" ]]
target=site/$suite
mkdir -p "$target/pool"
cp out/pool/*.deb "$target/pool/"
cp out/*.json "$target/"
bash apt-repository/index.sh "$target" "$suite"
