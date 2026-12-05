#!/bin/bash
# Permanently delete a user keystore file.
source "$(dirname "${BASH_SOURCE[0]}")/scripts/common.sh"
need jq

shopt -s nullglob
keys=("$USER_KEYSTORE"/*)
[ "${#keys[@]}" -gt 0 ] || die "no accounts in $USER_KEYSTORE"

echo "Accounts:"
jq -r '.address' "${keys[@]}" | nl -w1 -s') '

read -r -p "Number of the account to delete: " choice
# Validate BEFORE any arithmetic: bash arithmetic on raw input can run commands.
[[ "$choice" =~ ^[1-9][0-9]{0,5}$ ]] && [ "$choice" -le "${#keys[@]}" ] || die "invalid selection"
file="${keys[$((choice - 1))]}"

confirm "Deleting $file cannot be undone."
rm -- "$file"
echo "Deleted. The genesis allocation changes only after ./init.sh --reset"
