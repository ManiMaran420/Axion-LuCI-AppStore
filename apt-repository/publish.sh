set -euo pipefail
suite=$1
[[ $suite == test || $suite == main ]]
test -f out/passed
python3 - <<'PY'
import json
assert json.load(open('out/security-summary.json'))['status']=='passed','Security gate has not passed'
PY
(cd out && sha256sum -c SHA256SUMS)
export GNUPGHOME
GNUPGHOME=$(mktemp -d)
work=$(mktemp -d "$PWD/site/.axion-publish.XXXXXX")
target="$PWD/site/$suite"
cleanup(){
    if [[ -d "$work/previous" && ! -e "$target" ]]; then mv "$work/previous" "$target"; fi
    gpgconf --kill gpg-agent || true
    rm -rf "$GNUPGHOME" "$work"
}
trap cleanup EXIT
printf '%s' "$SIGNING_KEY" | gpg --batch --import
unset SIGNING_KEY
mapfile -t keys < <(gpg --list-secret-keys --with-colons | awk -F: '$1=="sec"{primary=1; next} $1=="fpr" && primary {print $10; primary=0}')
[[ ${#keys[@]} == 1 && ${keys[0]} == "$FINGERPRINT" && $FINGERPRINT =~ ^[0-9A-F]{40,64}$ ]]
# Build a fresh, complete snapshot; keep old versions for rollback but never
# expose a partially signed tree to the distribution commit.
stage="$work/snapshot"
mkdir -p "$stage/pool"
if [[ -d "$target" ]]; then
    # Preserve only a snapshot authenticated by this same authorized key.
    # Key rotation is a reviewed migration, not an implicit trust change.
    gpg --batch --export "$FINGERPRINT" > "$work/trusted.gpg"
    gpgv --keyring "$work/trusted.gpg" "$target/dists/$suite/InRelease"
    gpgv --keyring "$work/trusted.gpg" "$target/SHA256SUMS.asc" "$target/SHA256SUMS"
    (cd "$target" && sha256sum -c SHA256SUMS)
    cp -a "$target/." "$stage/"
fi
for deb in out/pool/*.deb; do
    old="$stage/pool/${deb##*/}"
    if [[ -e "$old" ]]; then cmp "$deb" "$old" || { echo 'Immutable version collision' >&2; exit 1; }; fi
done
cp out/pool/*.deb "$stage/pool/"
cp out/*.json "$stage/"
export AXION_SIGNING_FINGERPRINT="$FINGERPRINT"
bash apt-repository/index.sh "$stage" "$suite"
(cd "$stage" && sha256sum -c SHA256SUMS)
if [[ -d "$target" ]]; then mv "$target" "$work/previous"; fi
mv "$stage" "$target"
