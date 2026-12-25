#!/usr/bin/env bash
# Run only from your own machine after reviewing the code and permissions.
set -euo pipefail
cd "$(dirname "$0")/.."
for c in git gh python3; do command -v "$c" >/dev/null || { echo "Install $c before proceeding."; exit 1; }; done
python3 -m unittest discover -s tests -v
if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  gh auth login --hostname github.com --git-protocol https --web
fi
gh auth setup-git --hostname github.com
owner="$(gh api user --jq .login)"
read -r -p "Create a NEW private GitHub repository $owner/shardpilot and push reviewed source? [y/N] " confirm
[[ "$confirm" == "y" || "$confirm" == "Y" ]] || { echo "Cancelled."; exit 0; }
if [[ -d .git ]]; then echo "An existing Git checkout was detected. Review origin and use normal git push instead."; exit 1; fi
if gh repo view "$owner/shardpilot" >/dev/null 2>&1; then echo "Repository already exists. No files pushed."; exit 1; fi
git init -b main
git add -- .github .gitignore README.md src tests examples deploy docs scripts website
git diff --cached --check
git commit -m "Initial ShardPilot diagnostic prototype"
gh repo create "$owner/shardpilot" --private --source=. --remote=origin --push
gh repo view "$owner/shardpilot" --web
echo "Repository: https://github.com/$owner/shardpilot"
echo "Manual diagnostics: https://github.com/$owner/shardpilot/actions/workflows/diagnostics.yml"
