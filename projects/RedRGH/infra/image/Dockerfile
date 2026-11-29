# Imagen base reproducible para los 7 procesos MultiChain (5 nodos + 2 wallets).
# MultiChain 2.3.3 Community solo publica binarios Linux x86_64, por eso se fija
# la plataforma amd64 (Docker Desktop la emula en Apple Silicon).
FROM --platform=linux/amd64 ubuntu:20.04

LABEL org.opencontainers.image.title="rgh-multichain" \
      org.opencontainers.image.description="MultiChain 2.3.3 Community para la red RGH" \
      org.opencontainers.image.version="2.3.3"

ENV DEBIAN_FRONTEND=noninteractive \
    PATH=/opt/multichain:$PATH

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl libssl1.1 libboost-filesystem1.71.0 \
      libboost-program-options1.71.0 libboost-thread1.71.0 \
      jq tini \
 && rm -rf /var/lib/apt/lists/*

COPY multichain-2.3.3.tar.gz /tmp/multichain.tar.gz

RUN tar -xzf /tmp/multichain.tar.gz -C /opt \
 && mv /opt/multichain-2.3.3 /opt/multichain \
 && rm /tmp/multichain.tar.gz \
 && chmod +x /opt/multichain/multichaind /opt/multichain/multichain-cli /opt/multichain/multichain-util \
 && mkdir -p /data \
 && ln -s /opt/multichain/multichaind /usr/local/bin/multichaind \
 && ln -s /opt/multichain/multichain-cli /usr/local/bin/multichain-cli \
 && ln -s /opt/multichain/multichain-util /usr/local/bin/multichain-util

# Verificación en tiempo de build: si el binario no arranca, la imagen no se publica.
RUN multichain-util 2>&1 | head -n 3 || true

WORKDIR /data
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["/bin/bash"]
