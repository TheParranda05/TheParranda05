"""API HTTP y servidor de la interfaz web de la wallet RGH."""

import os
from decimal import Decimal
import secrets
from pathlib import Path

import qrcode
import qrcode.image.svg
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .rpc import RPCError
from .service import WalletError, service_from_env

STATIC_DIR = Path(__file__).resolve().parent / "static"
ASSET = os.environ.get("ASSET_NAME", "RGH")
CHAIN = os.environ.get("CHAIN_NAME", "rghchain")
ACCENT = os.environ.get("WALLET_ACCENT", "#7C5CFF")
WALLET_ID = os.environ.get("WALLET_ID", "wallet")
WALLET_NAME = os.environ.get("WALLET_NAME", "RGH Wallet")
BACKUP_TOKEN = os.environ.get("BACKUP_TOKEN", "")

app = FastAPI(
    title="RGH Wallet API",
    version="1.0.0",
    description="Wallet externa para la red permissionada RGH (MultiChain 2.3.3)",
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_service = None


def service():
    global _service
    if _service is None:
        _service = service_from_env()
    return _service


class SendRequest(BaseModel):
    to: str = Field(..., min_length=26, max_length=64)
    amount: Decimal = Field(..., gt=0, allow_inf_nan=False)
    comment: str = Field(default="", max_length=200)


class SignRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class VerifyRequest(BaseModel):
    address: str
    signature: str
    message: str


@app.exception_handler(WalletError)
async def wallet_error_handler(_request, exc):
    return JSONResponse(status_code=400, content={"error": str(exc)})


@app.exception_handler(RPCError)
async def rpc_error_handler(_request, exc):
    return JSONResponse(
        status_code=502,
        content={"error": exc.message, "code": exc.code},
    )


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"ok": True, "wallet": WALLET_ID}


@app.get("/api/config")
def config():
    return {
        "wallet_id": WALLET_ID,
        "wallet_name": WALLET_NAME,
        "accent": ACCENT,
        "asset": ASSET,
        "chain": CHAIN,
        "version": "1.0.0",
    }


@app.get("/api/health")
def health():
    try:
        info = service().rpc.call("getinfo")
        return {
            "ok": True,
            "chain": info.get("chainname"),
            "height": info.get("blocks"),
            "connections": info.get("connections"),
        }
    except RPCError as exc:
        return JSONResponse(
            status_code=503,
            content={"ok": False, "error": exc.message},
        )


@app.get("/api/overview")
def overview():
    return service().overview()


@app.get("/api/history")
def history(limit: int = Query(default=50, ge=1, le=200)):
    return {"transactions": service().history(limit=limit)}


@app.get("/api/tx/{txid}")
def transaction(txid: str):
    return service().transaction(txid)


@app.get("/api/network")
def network():
    return service().network()


@app.post("/api/send")
def send(payload: SendRequest):
    return service().send(payload.to, payload.amount, payload.comment)


@app.post("/api/sign")
def sign(payload: SignRequest):
    return service().sign_message(payload.message)


@app.post("/api/verify")
def verify(payload: VerifyRequest):
    return service().verify_message(payload.address, payload.signature, payload.message)


@app.get("/api/qr.svg", include_in_schema=False)
def qr():
    image = qrcode.make(
        service().address(),
        image_factory=qrcode.image.svg.SvgPathImage,
        box_size=12,
        border=2,
    )
    return Response(content=image.to_string(), media_type="image/svg+xml")


@app.get("/api/backup")
def backup(x_backup_token: str = Header(default="")):
    if not BACKUP_TOKEN or not secrets.compare_digest(x_backup_token, BACKUP_TOKEN):
        raise HTTPException(status_code=403, detail="Token de respaldo inválido")
    data = service().backup()
    return FileResponse(
        data["path"],
        media_type="application/octet-stream",
        filename=data["filename"],
        headers={"X-Backup-SHA256": data["sha256"]},
    )
