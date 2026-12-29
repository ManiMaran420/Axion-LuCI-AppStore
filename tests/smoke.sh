set -euo pipefail
[[ $(dpkg --print-architecture) == arm64 && $RUNNER_ENVIRONMENT == github-hosted ]]
export GNUPGHOME=$(mktemp -d)
trap 'gpgconf --kill gpg-agent; rm -rf "$GNUPGHOME"' EXIT
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Disposable CI <ci@example.invalid>' rsa2048 sign 1d
bash apt-repository/index.sh out test
sudo install -d /usr/share/axion/prebuilt /etc/apt/keyrings
sudo cp -r out/. /usr/share/axion/prebuilt/
sudo install -m 0644 out/axion.gpg /etc/apt/keyrings/axion-offline.gpg
sudo tee /etc/apt/sources.list.d/axion-offline.sources >/dev/null <<'SOURCES'
Types: deb
URIs: file:/usr/share/axion/prebuilt
Suites: test
Components: main
Architectures: arm64
Signed-By: /etc/apt/keyrings/axion-offline.gpg
SOURCES
# Refresh ALL configured signed sources. A restricted local-source update can
# clean the global Ubuntu APT lists and hide security upgrade candidates.
sudo apt-get update
apt-cache policy passwd libc6 libexpat1 python3.12
sudo apt-get -y install axion-actf
# First resolve the actual runtime closure, then upgrade its installed native
# packages on this disposable ARM64 runner before exercising any application.
mapfile -t observers < <(find out/pool -name '*-observer_*.deb' -printf '%f\n' | cut -d_ -f1 | sort)
test "${#observers[@]}" -ge 119
sudo apt-get -y install axion-luci-app-irqbalance axion-luci-app-hd-idle "${observers[@]}"
# Explicit native prerequisite on disposable CI; observers never start optional services.
sudo apt-get install -y --no-install-recommends irqbalance
python3 security/inventory.py "$RUNNER_TEMP/axion-security-root" out/dependency-inventory.json axion-actf axion-appstore axion-compat axion-luci-app-irqbalance axion-luci-app-hd-idle irqbalance "${observers[@]}"
mapfile -t runtime < <(python3 - <<'PYUPGRADE'
import json
for p in json.load(open('out/dependency-inventory.json'))['packages']:
    if not p['name'].startswith('axion-'): print(p['name']+(':'+p['architecture'] if p['architecture']!='all' else ''))
PYUPGRADE
)
test "${#runtime[@]}" -gt 0
sudo env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l apt-get -y --only-upgrade --no-install-recommends --no-remove install "${runtime[@]}"
# Begin the store install/remove exercise from an actual uninstalled state.
sudo apt-get -y purge axion-luci-app-hd-idle axion-luci-proto-modemmanager-observer
axion-test-data --stdout > out/ci-preflight.json
python3 - <<'PY'
import json
a=json.load(open("out/ci-preflight.json"))
assert len(a["applications"])>=200 and not any(x["full_port_certified"] for x in a["applications"])
assert len(a["live_samples"])==2
PY
python3 -I /usr/lib/axion/hardware.py > /tmp/axion-hardware.json
if python3 -I /usr/lib/axion/hardware.py kmod-unknown; then exit 1; fi
python3 tests/session.py
sudo apt-get -y install axion-luci-app-irqbalance axion-luci-app-hd-idle
node tests/views.js
sudo --preserve-env=RUNNER_ENVIRONMENT /usr/bin/python3 -I tests/native_control.py > out/control-test.json
python3 -c 'import json; assert json.load(open("out/control-test.json"))["real_native_service"]'
sudo apt-get -y install "${observers[@]}"
python3 tests/observers.py
python3 actf/trace_observers.py
axion-test-data --stdout > out/ci-preflight.json
python3 - "${#observers[@]}" <<'PYTEST'
import json,sys
r=json.load(open('out/ci-preflight.json'))
assert r['schema']==2 and r['observer_tests']['exercised']==int(sys.argv[1]),r['observer_tests']
assert r['observer_tests']['pending']==0,r['observer_tests']
assert not any(a['full_port_certified'] for a in r['applications'])
PYTEST
python3 security/inventory.py "$RUNNER_TEMP/axion-security-root" out/dependency-inventory.json axion-actf axion-appstore axion-compat axion-luci-app-irqbalance axion-luci-app-hd-idle irqbalance "${observers[@]}"
sudo apt-get -y purge "${observers[@]}"
test -z "$(find /usr/lib/axion/observers -name '*.json' -print 2>/dev/null || true)"
sudo apt-get -y purge axion-luci-app-irqbalance axion-luci-app-hd-idle axion-actf axion-appstore axion-compat
test ! -e /usr/bin/axion-appstore
test ! -e /usr/lib/axion/disk.js
rm -rf out/dists out/axion.gpg out/SHA256SUMS.asc
touch out/smoke-passed
