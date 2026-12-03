#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
OWNER="${GITHUB_OWNER:-feng-yifan}"
REPO="${GITHUB_REPO:-cosmicchaos}"
URL="https://github.com/$OWNER/$REPO.git"
if git remote get-url origin >/dev/null 2>&1; then git remote set-url origin "$URL"; else git remote add origin "$URL"; fi
if ! git diff --quiet || ! git diff --cached --quiet || [ -n "$(git ls-files --others --exclude-standard)" ]; then
  git add -A
  git commit -S -m "${COMMIT_MSG:-部署：更新站点与 GitHub Pages 配置}"
fi
gh auth setup-git >/dev/null 2>&1 || true
git push -u origin main
echo "Pushed. Pages 将通过 Actions 部署：https://$OWNER.github.io/$REPO/"
