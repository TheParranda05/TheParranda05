# Imagen del software de wallet RGH (Python 3.8 + MultiChain 2.3.3).
FROM --platform=linux/amd64 rgh/multichain:2.3.3

LABEL org.opencontainers.image.title="rgh-wallet" \
      org.opencontainers.image.description="Wallet externa RGH con API FastAPI y UI web" \
      org.opencontainers.image.version="1.0.0"

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/opt/rghwallet

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pip python3-setuptools \
 && rm -rf /var/lib/apt/lists/*

COPY wallets/requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir -r /tmp/requirements.txt

COPY wallets/rghwallet /opt/rghwallet/rghwallet

RUN printf '#!/usr/bin/env bash\nexec python3 -m rghwallet.cli "$@"\n' > /usr/local/bin/rgh-wallet \
 && chmod +x /usr/local/bin/rgh-wallet \
 && mkdir -p /data/backups

WORKDIR /data
