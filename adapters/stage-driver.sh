# Offline build only. Armbian maintainers review the result before inclusion.
set -euo pipefail
test -e /etc/armbian-release
test "$(uname -m)" = aarch64
test "$(id -u)" != 0
kernel=$(uname -r)
headers=/lib/modules/$kernel/build
test -s "$headers/Module.symvers"
test "$(make -s -C "$headers" kernelrelease)" = "$kernel"
source_dir=$(realpath "$1")
commit=$(git -C "$source_dir" rev-parse HEAD)
test -z "$(git -C "$source_dir" status --porcelain --ignored)"
[[ $2 =~ ^[a-zA-Z0-9_/-]+$ && $2 != /* && $2 != *..* ]]
grep -Fxq "$kernel $commit $2" manifests/armbian-reviewed.txt
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git -C "$source_dir" archive "$commit" | tar -x -C "$tmp"
test -z "$(find "$tmp" -type l -print -quit)"
make -C "$headers" M="$tmp/$2" -j1 modules
mkdir -p "driver-review/$kernel"
find "$tmp/$2" -name '*.ko' > "$tmp/list"
test -s "$tmp/list"
while IFS= read -r module; do
  test "$(modinfo -F vermagic "$module" | cut -d' ' -f1)" = "$kernel"
  readelf -h "$module" | grep -q AArch64
  cp "$module" "driver-review/$kernel/"
done < "$tmp/list"
