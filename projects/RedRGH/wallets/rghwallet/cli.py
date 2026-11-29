"""CLI del software de wallet RGH.

Uso dentro del contenedor:
    docker compose -f infra/docker-compose.yml exec wallet-alice \
        rgh-wallet status
"""

import argparse
import json
import sys

from .rpc import RPCError
from .service import WalletError, service_from_env


def _print(value):
    print(json.dumps(value, indent=2, ensure_ascii=False, default=str))


def build_parser():
    parser = argparse.ArgumentParser(
        prog="rgh-wallet",
        description="Wallet de línea de comandos para la red RGH",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Estado general de la wallet y de la red")
    sub.add_parser("balance", help="Saldo del activo RGH")
    sub.add_parser("address", help="Dirección pública de la wallet")
    sub.add_parser("network", help="Pares conectados y altura de la cadena")
    sub.add_parser("backup", help="Respaldo local del wallet.dat")

    send = sub.add_parser("send", help="Enviar RGH a otra wallet")
    send.add_argument("to", help="Dirección destino")
    send.add_argument("amount", help="Cantidad entera de RGH")
    send.add_argument("--comment", default="", help="Comentario local")

    history = sub.add_parser("history", help="Historial de transacciones del activo")
    history.add_argument("--limit", type=int, default=20)

    sign = sub.add_parser("sign", help="Firmar un mensaje con la clave de la wallet")
    sign.add_argument("message")

    verify = sub.add_parser("verify", help="Verificar una firma")
    verify.add_argument("address")
    verify.add_argument("signature")
    verify.add_argument("message")

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    wallet = service_from_env()
    try:
        if args.command == "status":
            _print(wallet.overview())
        elif args.command == "balance":
            _print({"asset": wallet.asset, "balance": str(wallet.balance())})
        elif args.command == "address":
            _print({"address": wallet.address()})
        elif args.command == "network":
            _print(wallet.network())
        elif args.command == "backup":
            _print(wallet.backup())
        elif args.command == "send":
            _print(wallet.send(args.to, args.amount, args.comment))
        elif args.command == "history":
            _print({"transactions": wallet.history(args.limit)})
        elif args.command == "sign":
            _print(wallet.sign_message(args.message))
        elif args.command == "verify":
            _print(wallet.verify_message(args.address, args.signature, args.message))
        else:  # pragma: no cover
            raise WalletError("Comando desconocido")
    except (WalletError, RPCError) as exc:
        print("ERROR: {}".format(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
