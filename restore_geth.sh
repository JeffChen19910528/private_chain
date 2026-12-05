#!/bin/bash
# Restore a backup into a clean data/; the previous directory is kept aside.
source "$(dirname "${BASH_SOURCE[0]}")/scripts/common.sh"
need tar sha256sum

BACKUP_DIR="${BACKUP_DIR:-$HOME/backup}"
shopt -s nullglob
backups=("$BACKUP_DIR"/*.tar.gz)
[ "${#backups[@]}" -gt 0 ] || die "no backups in $BACKUP_DIR"

for i in "${!backups[@]}"; do echo "[$i] ${backups[$i]}"; done
read -r -p "Number of the backup to restore: " choice
[[ "$choice" =~ ^(0|[1-9][0-9]{0,5})$ ]] && [ "$choice" -lt "${#backups[@]}" ] || die "invalid selection"
archive="${backups[$choice]}"

geth_is_running && die "stop geth before restoring"

[ -f "$archive.sha256" ] || die "missing checksum $archive.sha256"
(cd "$BACKUP_DIR" && sha256sum -c "$(basename "$archive").sha256" >/dev/null) ||
  die "checksum mismatch"

# Only plain files and directories with relative, non-climbing paths.
listing=$(tar -tzf "$archive")
if grep -Eq '^/|(^|/)\.\.(/|$)' <<<"$listing"; then die "archive contains unsafe paths"; fi
types=$(tar -tvzf "$archive")
if grep -qv '^[-d]' <<<"$types"; then die "archive contains links or special files"; fi

staging=$(mktemp -d "./restore.XXXXXX")
trap 'rm -rf "$staging"' EXIT
tar -xzf "$archive" -C "$staging"
if [ -e "$DATA_DIR" ]; then
  previous="$DATA_DIR.bak.$(date +%Y%m%d%H%M%S)"
  mv "$DATA_DIR" "$previous"
  echo "Previous data kept in $previous"
fi
mv "$staging" "$DATA_DIR"
trap - EXIT
echo "Restore complete."
