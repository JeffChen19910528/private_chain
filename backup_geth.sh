#!/bin/bash
# Archive data/ (contains keys: keep the backup private).
source "$(dirname "${BASH_SOURCE[0]}")/scripts/common.sh"
need tar sha256sum

BACKUP_DIR="${BACKUP_DIR:-$HOME/backup}"
[ -d "$DATA_DIR" ] || die "data directory $DATA_DIR does not exist"
geth_is_running && die "stop geth first; copying a live database corrupts the backup"

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
name="ethereum_backup_$(date +%Y%m%d%H%M%S).tar.gz"
tar -czf "$BACKUP_DIR/$name" --exclude='./geth.ipc' -C "$DATA_DIR" .
(cd "$BACKUP_DIR" && sha256sum "$name" > "$name.sha256")
echo "Backup saved: $BACKUP_DIR/$name"
