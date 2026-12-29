set -euo pipefail
[[ $(dpkg --print-architecture) == arm64 && $RUNNER_ENVIRONMENT == github-hosted ]]
export GNUPGHOME=$(mktemp -d)
trap 'gpgconf --kill gpg-agent; rm -rf "$GNUPGHOME"' EXIT
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Disposable CI <ci@example.invalid>' rsa2048 sign 1d
bash apt-repository/index.sh out test
sudo cp -r out /var/tmp/axion-ci
echo 'deb [arch=arm64 signed-by=/var/tmp/axion-ci/axion.gpg] file:/var/tmp/axion-ci test main' | sudo tee /etc/apt/sources.list.d/axion.list
sudo apt-get -o Dir::Etc::sourcelist=sources.list.d/axion.list -o Dir::Etc::sourceparts=- update
sudo apt-get -y install axion-appstore
python3 -I /usr/lib/axion/hardware.py > /tmp/axion-hardware.json
if python3 -I /usr/lib/axion/hardware.py kmod-unknown; then exit 1; fi
python3 tests/session.py
sudo apt-get -y install axion-luci-app-irqbalance axion-luci-app-hd-idle
node tests/views.js
sudo apt-get -y purge axion-luci-app-irqbalance axion-luci-app-hd-idle axion-appstore axion-compat
test ! -e /usr/bin/axion-appstore
test ! -e /usr/lib/axion/disk.js
rm -rf out/dists out/axion.gpg out/SHA256SUMS.asc
touch out/passed
