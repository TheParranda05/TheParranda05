#!/usr/bin/env python3
"""Download the pinned upstream binary; never commit vendor archives."""
import hashlib
from pathlib import Path
import tempfile
import urllib.request

URL = 'https://www.multichain.com/download/multichain-2.3.3.tar.gz'
# Digest of the 2.3.3 archive used by this project (not a vendor signature).
SHA256 = '5b63571281a17bc5d2d8568fe23e87ffed54d9ee868b7de89db60af3e55bb9b7'
TARGET = Path(__file__).resolve().parents[1] / 'infra/image/multichain-2.3.3.tar.gz'

def verify(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != SHA256:
        raise ValueError('SHA-256 incorrecto; no se utilizará el archivo')

def main():
    if TARGET.exists():
        verify(TARGET)
        print('MultiChain 2.3.3: archivo local verificado')
        return
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=TARGET.parent, delete=False) as output:
            temporary = Path(output.name)
            with urllib.request.urlopen(URL, timeout=60) as response:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
        verify(temporary)
        temporary.replace(TARGET)
        print('MultiChain 2.3.3: descarga y SHA-256 correctos')
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

if __name__ == '__main__':
    main()
