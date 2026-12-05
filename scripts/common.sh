# shellcheck shell=bash disable=SC2034
# Shared by the shell scripts; source, don't execute.
set -euo pipefail
umask 077   # everything we create (keys, passwords, backups) is owner-only

cd "$(dirname "${BASH_SOURCE[0]}")/.."

DATA_DIR="data"
USER_KEYSTORE="$DATA_DIR/keystore"          # user keys: used by clients only
SIGNER_KEYSTORE="$DATA_DIR/signer-keystore" # block signer: the node's only keystore
SIGNER_PASSWORD="$DATA_DIR/signer.pass"
SIGNER_ADDRESS="$DATA_DIR/signer.address"

die() { echo "Error: $*" >&2; exit 1; }

need() {
  local tool
  for tool in "$@"; do
    command -v "$tool" >/dev/null 2>&1 || die "'$tool' is required but not installed"
  done
}

need_geth() {
  need geth
  grep -q '^Version: 1\.13\.' <<<"$(geth version)" ||
    die "geth 1.13.x is required (Clique PoA was removed in 1.14); see readme.md"
}

geth_is_running() { command -v pgrep >/dev/null 2>&1 && pgrep -x geth >/dev/null 2>&1; }

confirm() {
  local answer
  read -r -p "$1 Type 'yes' to continue: " answer
  [ "$answer" = "yes" ] || die "aborted"
}
