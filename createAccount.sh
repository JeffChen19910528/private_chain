#!/bin/bash
# Create a user account. geth prompts for the password (hidden) and nothing
# stores it. Usage: ./createAccount.sh [--password-file FILE]
source "$(dirname "${BASH_SOURCE[0]}")/scripts/common.sh"
need_geth

args=()
if [ "${1:-}" = "--password-file" ]; then
  [ -f "${2:-}" ] || die "password file not found"
  args=(--password "$2")
fi

mkdir -p "$USER_KEYSTORE"
geth --datadir "$DATA_DIR" --keystore "$USER_KEYSTORE" account new ${args[@]+"${args[@]}"}

if [ -d "$DATA_DIR/geth/chaindata" ]; then
  echo "Note: the chain already exists, so this account is not pre-funded."
  echo "Run ./init.sh --reset to rebuild the chain, or transfer funds to it."
else
  echo "Create more accounts if needed, then run ./init.sh"
fi
