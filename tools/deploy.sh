#!/usr/bin/env bash
# Builds the map and publishes dist/ to the gh-pages branch (GitHub Pages serves it).
# GitHub Actions is not used: Pages builds the branch itself.
set -euo pipefail
cd "$(dirname "$0")/.."
remote=$(git remote get-url origin)
rm -rf dist
npm run buildmap
touch dist/.nojekyll
tmp=$(mktemp -d)
cp -r dist/. "$tmp"
cd "$tmp"
git init -q -b gh-pages
git add -A
git -c user.name="$(git -C "$OLDPWD" config user.name || echo deploy)" \
    -c user.email="$(git -C "$OLDPWD" config user.email || echo deploy@localhost)" \
    commit -qm "Deploy $(git -C "$OLDPWD" rev-parse --short HEAD)"
git push -qf "$remote" gh-pages
cd - >/dev/null
rm -rf "$tmp"
echo "Published. GitHub Pages updates within a minute or two."
