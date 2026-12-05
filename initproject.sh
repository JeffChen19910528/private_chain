#!/bin/bash
# One-time setup: private data directory, executable scripts, contract deps.
source "$(dirname "${BASH_SOURCE[0]}")/scripts/common.sh"

mkdir -p "$USER_KEYSTORE"
chmod 700 "$DATA_DIR" "$USER_KEYSTORE"
chmod u+x ./*.sh
if command -v npm >/dev/null 2>&1; then
  npm ci --prefix contracts --ignore-scripts
else
  echo "npm not found: install it before compiling contracts."
fi
