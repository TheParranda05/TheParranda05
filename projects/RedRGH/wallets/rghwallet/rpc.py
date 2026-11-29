"""Cliente JSON-RPC mínimo para MultiChain (sin dependencias externas)."""

import base64
import json
import socket
import urllib.error
import urllib.request


class RPCError(Exception):
    """Error devuelto por el demonio MultiChain."""

    def __init__(self, code, message):
        self.code = code
        self.message = message
        super().__init__("[{}] {}".format(code, message))


class MultiChainRPC:
    """Cliente HTTP JSON-RPC 1.0 con autenticación básica."""

    def __init__(self, host="127.0.0.1", port=8570, user="rghrpc",
                 password="", timeout=20):
        self.url = "http://{}:{}/".format(host, port)
        self.timeout = timeout
        token = base64.b64encode(
            "{}:{}".format(user, password).encode("utf-8")
        ).decode("ascii")
        self._auth = "Basic {}".format(token)

    def call(self, method, *params):
        payload = json.dumps(
            {
                "jsonrpc": "1.0",
                "id": "rgh-wallet",
                "method": method,
                "params": list(params),
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            self.url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": self._auth,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            try:
                data = json.loads(body)
            except ValueError:
                raise RPCError(exc.code, body.strip() or "HTTP {}".format(exc.code))
            error = data.get("error") or {}
            raise RPCError(error.get("code", exc.code), error.get("message", body))
        except (urllib.error.URLError, socket.timeout) as exc:
            raise RPCError(-1, "No se pudo conectar con el nodo: {}".format(exc))

        try:
            data = json.loads(body)
        except ValueError:
            raise RPCError(-1, "Respuesta RPC inválida: {}".format(body[:200]))

        if data.get("error"):
            error = data["error"]
            raise RPCError(error.get("code", -1), error.get("message", "error RPC"))
        return data.get("result")
