set -eu
mkdir site
git init -b distribution site
git -C site remote add origin "https://github.com/$GITHUB_REPOSITORY.git"
git -C site config user.name 'github-actions[bot]'
git -C site config user.email '41898282+github-actions[bot]@users.noreply.github.com'
if git -C site ls-remote --exit-code origin refs/heads/distribution; then
 git -C site fetch --depth=1 origin distribution
 git -C site reset --hard FETCH_HEAD
fi
