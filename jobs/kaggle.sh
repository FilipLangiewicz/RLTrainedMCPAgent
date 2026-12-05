#!/usr/bin/env bash
# Run the Kaggle CLI of the project with the correct account.
# Usage: [KAGGLE_ACCOUNT=<user>] bash jobs/kaggle.sh <arguments of the kaggle command>
# The CLI uses the token in .kaggle/<KAGGLE_ACCOUNT>/access_token (default account: combainsidm).
# Without this file, it uses .kaggle/access_token, then the personal credentials (~/.kaggle/access_token).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOKEN="$ROOT/.kaggle/${KAGGLE_ACCOUNT:-combainsidm}/access_token"
[ -s "$TOKEN" ] || TOKEN="$ROOT/.kaggle/access_token"
# The value, not the path: a Windows Python does not know the Git Bash paths.
if [ -s "$TOKEN" ]; then
  export KAGGLE_API_TOKEN="$(tr -d '[:space:]' < "$TOKEN")"
fi
for KAGGLE in "$ROOT/.venv/Scripts/kaggle.exe" "$ROOT/.venv/bin/kaggle"; do
  [ -x "$KAGGLE" ] && exec "$KAGGLE" "$@"
done
echo "kaggle.sh: no Kaggle CLI in $ROOT/.venv" >&2
exit 127
