#!/bin/bash
# Run the PoA node. The node holds only the block signer key, never user keys.
# Console: geth attach data/geth.ipc
source "$(dirname "${BASH_SOURCE[0]}")/scripts/common.sh"
need_geth

[ -f "$SIGNER_ADDRESS" ] && [ -d "$DATA_DIR/geth/chaindata" ] || die "run ./init.sh first"
signer="0x$(tr -d '\r\n' < "$SIGNER_ADDRESS")"

HTTP_ADDR="${HTTP_ADDR:-127.0.0.1}"
HTTP_PORT="${HTTP_PORT:-8545}"
case "$HTTP_ADDR" in
  127.0.0.1|localhost|::1) ;;
  *) [ "${ALLOW_REMOTE_RPC:-0}" = "1" ] ||
       die "refusing to expose RPC on $HTTP_ADDR (set ALLOW_REMOTE_RPC=1 behind a firewall)" ;;
esac

# No CORS, restricted Host header, no personal/admin/debug namespaces.
# --allow-insecure-unlock is needed to seal blocks while HTTP is on. Residual
# risk: the signer is not pre-funded but collects priority fees, and anyone who
# can reach the RPC port can spend those. Keep the port private.
exec geth --datadir "$DATA_DIR" --keystore "$SIGNER_KEYSTORE" \
  --networkid 10 --nodiscover --maxpeers 0 \
  --http --http.addr "$HTTP_ADDR" --http.port "$HTTP_PORT" \
  --http.vhosts "localhost,127.0.0.1" --http.api "eth,net,web3" \
  --unlock "$signer" --password "$SIGNER_PASSWORD" --allow-insecure-unlock \
  --mine --miner.etherbase "$signer" --miner.gaslimit 300000000 \
  --txpool.accountslots 512 --txpool.globalslots 50000 \
  --txpool.accountqueue 512 --txpool.globalqueue 10000
