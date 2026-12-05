#!/bin/bash
# Build a Clique genesis block that pre-funds every user account.
# Usage: ./init.sh [--reset [--yes]]    (--reset erases chain data, keeps keys)
source "$(dirname "${BASH_SOURCE[0]}")/scripts/common.sh"
need_geth
need jq od

reset=0 assume_yes=0
for arg in "$@"; do
  case "$arg" in
    --reset) reset=1 ;;
    --yes) assume_yes=1 ;;
    *) die "unknown argument: $arg" ;;
  esac
done

shopt -s nullglob
keys=("$USER_KEYSTORE"/*)
[ "${#keys[@]}" -gt 0 ] || die "no accounts in $USER_KEYSTORE; run ./createAccount.sh first"

if [ -d "$DATA_DIR/geth/chaindata" ]; then
  [ "$reset" -eq 1 ] || die "chain already initialised (use ./init.sh --reset to erase it)"
  geth_is_running && die "stop geth before resetting"
  [ "$assume_yes" -eq 1 ] || confirm "This ERASES all blocks and deployed contracts."
  rm -rf "$DATA_DIR/geth"
fi

mkdir -p "$DATA_DIR"
chmod 700 "$DATA_DIR"

if [ ! -f "$SIGNER_ADDRESS" ]; then
  echo "Creating block signer account..."
  rm -rf "$SIGNER_KEYSTORE"
  mkdir -p "$SIGNER_KEYSTORE"
  od -An -N32 -tx1 /dev/urandom | tr -d ' \n' > "$SIGNER_PASSWORD"
  geth --datadir "$DATA_DIR" --keystore "$SIGNER_KEYSTORE" \
       account new --password "$SIGNER_PASSWORD" >/dev/null
  jq -r '.address' "$SIGNER_KEYSTORE"/* > "$SIGNER_ADDRESS"
fi
signer=$(tr -d '\r\n' < "$SIGNER_ADDRESS")
[[ "$signer" =~ ^[0-9a-fA-F]{40}$ ]] || die "invalid signer address in $SIGNER_ADDRESS"

# One jq process for all key files, so the cost stays linear in accounts.
alloc=$(jq -s '
  map(.address
      | if test("^[0-9a-fA-F]{40}$") then . else error("bad address in keystore") end
      | {("0x" + .): {balance: "200000000000000000000"}})
  | add' "${keys[@]}")

# Clique extraData: 32 bytes vanity + signer list + 65 bytes seal.
extra="0x$(printf '%064d' 0)${signer}$(printf '%0130d' 0)"

# The tracked genesis.json is a template; the generated file lives in data/.
jq --arg extra "$extra" --slurpfile alloc <(printf '%s' "$alloc") \
   '.extraData = $extra | .alloc = $alloc[0]' genesis.json > "$DATA_DIR/genesis.json"

geth --datadir "$DATA_DIR" init "$DATA_DIR/genesis.json"
echo "Done: ${#keys[@]} account(s) funded."
