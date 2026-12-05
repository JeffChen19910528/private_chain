# private_chain

A local private Ethereum chain (geth, Clique proof-of-authority) with
contracts and Python tooling for demonstrating double-spend attacks.

## Design

| Component | Holds | Notes |
|---|---|---|
| geth node | only the block-signer key | RPC on loopback, `eth,net,web3` only, no CORS |
| Python scripts | user keys, decrypted on demand | sign locally; passwords are prompted, never stored |
| `contracts/src/` | `ERC20Token`, `AccountLedger` | deployed by default |
| `contracts/src/lab/` | `VulnerableERC20` | **intentionally broken**; deployed only with `--lab`, chain id 10 only |

## Requirements

- Python 3.9+, Node/npm (only to fetch OpenZeppelin)
- Either **geth 1.13.x** + `jq` + bash, or Docker. geth 1.14 removed Clique.

## Setup (native geth)

```bash
./initproject.sh          # data dir, contract dependencies
./createAccount.sh        # repeat; the demos need at least two accounts
./init.sh                 # genesis + block signer
./start.sh                # foreground; console: geth attach data/geth.ipc
```

## Setup (Docker)

```bash
mkdir -p data/keystore
docker compose build
docker compose run --rm chain ./createAccount.sh   # repeat
docker compose up -d
npm ci --prefix contracts --ignore-scripts
```

## Python tooling

```bash
pip install -r requirements.txt          # runtime
pip install -r requirements-dev.txt      # + pytest
python scripts/compile_deploy.py --lab   # compile and deploy
python scripts/run_demo.py               # same-nonce double-spend race
python scripts/exploit_vulnerable_erc20.py
python scripts/decrypt_keystore.py       # writes an UNENCRYPTED private_key.txt
python scripts/stress_test.py            # load test (loopback only)
pytest tests/ -v                         # unit tests, no chain needed
```

Scripts prompt for keystore passwords. For unattended runs against a throwaway
chain you can set `CHAIN_PASSWORD`. See `.env.example` for other settings.

## Account and data scripts

- `createAccount.sh` / `deleteAccount.sh` - manage user keystore files.
- `init.sh --reset` - erase chain data (keys are kept) and rebuild genesis.
- `backup_geth.sh` / `restore_geth.sh` - stop geth first. Backups contain keys;
  they are written owner-only with a SHA-256 checksum. Restore keeps the
  previous `data/` as `data.bak.<timestamp>`.
  With Docker, chain data lives in the `chaindata` volume, which these two
  scripts do not cover.

## Upgrading from the proof-of-work version

Old chain data is incompatible. Keep `data/keystore`, delete `data/geth`, then
run `./init.sh` and redeploy. Delete any old `password.txt`, `address.txt` and
`private_key.txt`.

**Keys committed in this repository's history** (`private_key.txt`, `index.py`
in old commits) are public. Never use them, or those accounts, anywhere.

## Security notes

- Do not publish port 8545 beyond loopback. `start.sh` refuses a non-loopback
  `HTTP_ADDR` unless `ALLOW_REMOTE_RPC=1`.
- Residual risk: sealing requires the signer to stay unlocked, and it collects
  priority fees. Anyone who can reach the RPC port can spend those fees (not
  user funds). If that matters, run the sealer without HTTP and serve RPC from
  a second, key-less node.
