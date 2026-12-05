"""Interactively export the raw private key from a keystore file."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chain_tools.config import PROJECT_ROOT
from chain_tools.wallet import decrypt_keystore, list_keystore_files, read_password, write_secret_file

OUTPUT_FILE = PROJECT_ROOT / "private_key.txt"


def main():
    files = list_keystore_files()
    print("Keystore files:")
    for idx, path in enumerate(files, 1):
        print(f"{idx}. {path.name}")

    choice = input("Number of the keystore file to decrypt: ").strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(files):
        sys.exit("Invalid selection.")
    if OUTPUT_FILE.exists():
        sys.exit(f"{OUTPUT_FILE} already exists; delete it first.")
    print("This writes an UNENCRYPTED private key to disk.")
    if input("Type 'yes' to continue: ").strip() != "yes":
        sys.exit("Aborted.")

    try:
        key = decrypt_keystore(files[int(choice) - 1], read_password())
    except ValueError as exc:
        sys.exit(f"Error: {exc}")
    write_secret_file(OUTPUT_FILE, "0x" + key.hex())
    print(f"Private key saved to {OUTPUT_FILE}. Delete it when you are done.")


if __name__ == "__main__":
    main()
