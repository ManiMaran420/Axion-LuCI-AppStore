set -euo pipefail
cd "$1"
suite=$2
[[ $suite == test || $suite == main ]]
dst=dists/$suite
dir=$dst/main/binary-arm64
mkdir -p "$dir"
dpkg-scanpackages --multiversion pool /dev/null > "$dir/Packages"
gzip -n -c "$dir/Packages" > "$dir/Packages.gz"
rm -f "$dst"/{Release,InRelease,Release.gpg}
apt-ftparchive -o APT::FTPArchive::Release::Origin=Axion -o APT::FTPArchive::Release::Suite="$suite" -o APT::FTPArchive::Release::Codename="$suite" -o APT::FTPArchive::Release::Architectures=arm64 -o APT::FTPArchive::Release::Components=main release "$dst" > Release.tmp
mv Release.tmp "$dst/Release"
signer=()
if [[ -n ${AXION_SIGNING_FINGERPRINT:-} ]]; then
    signer=(--local-user "${AXION_SIGNING_FINGERPRINT}!")
    gpg --batch --export "$AXION_SIGNING_FINGERPRINT" > axion.gpg
else
    gpg --batch --export > axion.gpg
fi
gpg --batch --yes "${signer[@]}" --clearsign -o "$dst/InRelease" "$dst/Release"
gpg --batch --yes "${signer[@]}" -ab -o "$dst/Release.gpg" "$dst/Release"
gpgv --keyring "$PWD/axion.gpg" "$dst/InRelease"
sha256sum pool/*.deb *.json > SHA256SUMS
gpg --batch --yes "${signer[@]}" -ab -o SHA256SUMS.asc SHA256SUMS
gpgv --keyring "$PWD/axion.gpg" "$dst/Release.gpg" "$dst/Release"
gpgv --keyring "$PWD/axion.gpg" SHA256SUMS.asc SHA256SUMS
