FROM ethereum/client-go:v1.13.15
RUN apk add --no-cache bash jq coreutils
WORKDIR /chain
COPY genesis.json *.sh ./
COPY scripts/common.sh scripts/
RUN chmod +x ./*.sh
ENTRYPOINT []
CMD ["bash", "-c", "[ -d data/geth/chaindata ] || ./init.sh; exec ./start.sh"]
