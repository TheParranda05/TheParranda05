/* RGH Wallet - interfaz web (sin dependencias, sin build step). */

const state = {
  config: null,
  overview: null,
  txs: [],
  confirming: false,
  pendingTransfer: null,
  busy: false,
  online: true,
  lastError: null,
};

const $ = (id) => document.getElementById(id);
const fmt = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 8 });
const short = (value) => {
  if (!value) return "—";
  return value.length > 16 ? `${value.slice(0, 7)}…${value.slice(-6)}` : value;
};
const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  let body = null;
  try { body = await response.json(); } catch (_) { /* respuesta vacía */ }
  if (!response.ok) {
    const message = (body && (body.error || body.detail)) || `HTTP ${response.status}`;
    throw new Error(message);
  }
  return body;
}

function toast(message, kind = "") {
  const node = $("toast");
  node.textContent = message;
  node.className = `toast ${kind}`;
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => node.classList.add("hidden"), 4200);
}

function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text);
  }
  const area = document.createElement("textarea");
  area.value = text;
  area.style.position = "fixed";
  area.style.opacity = "0";
  document.body.appendChild(area);
  area.select();
  document.execCommand("copy");
  area.remove();
  return Promise.resolve();
}

/* ------------------------------------------------------------------ render */

function renderOverview() {
  const data = state.overview;
  if (!data) return;

  $("balance").textContent = fmt.format(Number(data.balance.asset || 0));
  $("address").textContent = data.wallet.address;
  $("wallet-pill").textContent = data.wallet.name;
  $("height").textContent = fmt.format(Number(data.chain.height || 0));
  $("peers").textContent = data.chain.connections ?? "0";
  $("supply").textContent = `${fmt.format(Number(data.asset.supply || 0))}`;
  $("sync-state").textContent = data.chain.synced ? "Sincronizada" : "Sincronizando";
  $("chain-badge").textContent = data.chain.name || "rghchain";
  $("net-name").textContent = data.chain.name || "rghchain";
  $("chain-desc").textContent = data.chain.description || "Cadena permissionada RGH.";
  $("protocol").textContent = `protocolo ${data.chain.protocol_version || "—"} · bloque ${data.chain.target_block_time || "—"} s`;

  const peers = data.peers || [];
  $("peer-list").innerHTML = peers.length
    ? peers.slice(0, 5).map((peer) => `
        <li>
          <span class="dot small"></span>
          <code>${esc(peer.addr)}</code>
          <span class="peer-height">${fmt.format(Number(peer.synced_blocks || 0))}</span>
        </li>`).join("")
    : `<li class="muted">Sin pares conectados todavía.</li>`;

  $("net-dot").className = `dot${data.chain.synced ? "" : " offline"}`;
  $("last-update").textContent = `Actualizado ${new Date().toLocaleTimeString("es-CO")}`;
}

function txLabel(tx) {
  if (tx.category === "issue") return "Emisión inicial";
  return tx.direction === "in" ? "Recibido" : "Enviado";
}

function renderHistory() {
  const container = $("activity");
  if (!state.txs.length) {
    container.innerHTML = `<div class="empty">Todavía no hay movimientos de RGH en esta wallet.</div>`;
    return;
  }

  container.innerHTML = state.txs.map((tx) => {
    const incoming = tx.direction === "in";
    const icon = tx.category === "issue" ? "◈" : incoming ? "↓" : "↑";
    const cls = tx.category === "issue" ? "issue" : incoming ? "in" : "out";
    const counterpart = tx.category === "issue"
      ? "Suministro inicial"
      : (tx.counterparty || []).map(short).join(", ") || "—";
    const amount = `${incoming ? "+" : "−"}${fmt.format(Number(tx.amount))}`;
    const when = tx.time ? new Date(tx.time * 1000).toLocaleString("es-CO", {
      day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit",
    }) : "—";
    const confirmed = tx.confirmations > 0;
    return `
      <article class="tx" data-txid="${esc(tx.txid)}" title="Copiar txid">
        <div class="tx-icon ${cls}">${icon}</div>
        <div class="tx-main">
          <div class="tx-title">
            ${txLabel(tx)}
            <span class="pill ${confirmed ? "confirmed" : "pending"}">
              ${confirmed ? `${tx.confirmations} conf.` : "pendiente"}
            </span>
          </div>
          <div class="tx-sub">${esc(counterpart)} · ${esc(when)}${tx.comment ? ` · ${esc(tx.comment)}` : ""}</div>
        </div>
        <div class="tx-amount ${incoming ? "in" : "out"}">
          ${amount} RGH
          <small>bloque ${tx.blockheight ?? "—"}</small>
        </div>
      </article>`;
  }).join("");

  container.querySelectorAll(".tx").forEach((node) => {
    node.addEventListener("click", () => {
      copyText(node.dataset.txid)
        .then(() => toast("txid copiado al portapapeles"))
        .catch(() => toast("No se pudo copiar", "error"));
    });
  });
}

/* ------------------------------------------------------------------- datos */

async function refresh({ silent = false } = {}) {
  try {
    const [overview, history] = await Promise.all([
      api("/api/overview"),
      api("/api/history?limit=40"),
    ]);
    state.overview = overview;
    state.txs = history.transactions || [];
    renderOverview();
    renderHistory();
    state.online = true;
    state.lastError = null;
  } catch (error) {
    state.online = false;
    $("net-dot").className = "dot offline";
    $("sync-state").textContent = "Sin conexión";
    if (!silent && state.lastError !== error.message) {
      toast(`Wallet sin conexión: ${error.message}`, "error");
    }
    state.lastError = error.message;
  }
}

/* ------------------------------------------------------------------ envío */

function readAmount() {
  const raw = $("amount").value.trim();
  const value = Number(raw);
  if (!raw || !Number.isFinite(value) || value <= 0) {
    throw new Error("Introduce una cantidad válida");
  }
  if (!Number.isSafeInteger(value)) {
    throw new Error("RGH usa unidades enteras: no se admiten fracciones");
  }
  return value;
}

function showConfirm() {
  const to = $("to").value.trim();
  if (to.length < 26) {
    toast("Dirección destino inválida", "error");
    return;
  }
  let amount;
  try { amount = readAmount(); } catch (error) { toast(error.message, "error"); return; }

  const balance = Number(state.overview?.balance.asset || 0);
  if (amount > balance) {
    toast("Saldo insuficiente para esta transferencia", "error");
    return;
  }

  $("confirm-amount").textContent = `${fmt.format(amount)} RGH`;
  $("confirm-to").textContent = to;
  $("confirm-rest").textContent = `${fmt.format(balance - amount)} RGH`;
  $("confirm-box").classList.remove("hidden");
  $("send-btn").classList.add("hidden");
  state.pendingTransfer = { to, amount, comment: $("comment").value.trim() };
  state.confirming = true;
}

function resetSend() {
  state.confirming = false;
  state.pendingTransfer = null;
  $("confirm-box").classList.add("hidden");
  $("send-btn").classList.remove("hidden");
  $("send-btn").disabled = false;
}

async function confirmSend() {
  if (state.busy || !state.confirming || !state.pendingTransfer) return;
  const { to, amount, comment } = state.pendingTransfer;

  state.busy = true;
  $("confirm-send").disabled = true;
  $("confirm-send").textContent = "Enviando…";
  try {
    const result = await api("/api/send", {
      method: "POST",
      body: JSON.stringify({ to, amount, comment }),
    });
    $("send-result").classList.remove("hidden");
    $("result-txid").textContent = result.txid;
    $("result-meta").textContent = `${fmt.format(amount)} RGH → ${short(to)} · pendiente de confirmación`;
    $("send-form").reset();
    resetSend();
    toast("Transferencia difundida a la red RGH", "success");
    await refresh({ silent: true });
    setTimeout(() => refresh({ silent: true }), 6000);
  } catch (error) {
    toast(error.message, "error");
  } finally {
    state.busy = false;
    $("confirm-send").disabled = false;
    $("confirm-send").textContent = "Confirmar y enviar";
  }
}

/* ------------------------------------------------------------------ inicio */

async function boot() {
  try {
    const config = await api("/api/config");
    state.config = config;
    document.documentElement.style.setProperty("--accent", config.accent);
    document.body.dataset.wallet = config.wallet_id;
    document.title = `${config.wallet_name} · RGH Wallet`;
    $("wallet-pill").textContent = config.wallet_name;
    $("qr-address").textContent = "—";
  } catch (error) {
    toast(`No se pudo cargar la configuración: ${error.message}`, "error");
  }

  await refresh();
  setInterval(() => { if (!document.hidden) refresh({ silent: true }); }, 6000);
}

/* ----------------------------------------------------------------- eventos */

$("send-form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (!state.confirming) showConfirm();
});
$("confirm-send").addEventListener("click", confirmSend);
$("cancel-send").addEventListener("click", resetSend);
$("send-form").addEventListener("input", () => {
  if (state.confirming && !state.busy) resetSend();
});
$("max-btn").addEventListener("click", () => {
  resetSend();
  const balance = Number(state.overview?.balance.asset || 0);
  $("amount").value = String(Math.floor(balance));
});

$("copy-address").addEventListener("click", () => {
  copyText($("address").textContent)
    .then(() => toast("Dirección copiada"))
    .catch(() => toast("No se pudo copiar", "error"));
});

$("refresh-btn").addEventListener("click", () => refresh());

$("show-qr").addEventListener("click", () => {
  const address = $("address").textContent;
  $("qr-address").textContent = address;
  $("qr-image").src = `/api/qr.svg?ts=${Date.now()}`;
  $("qr-modal").classList.remove("hidden");
});
$("qr-close").addEventListener("click", () => $("qr-modal").classList.add("hidden"));
$("qr-modal").addEventListener("click", (event) => {
  if (event.target === $("qr-modal")) $("qr-modal").classList.add("hidden");
});
$("qr-copy").addEventListener("click", () => {
  copyText($("qr-address").textContent)
    .then(() => toast("Dirección copiada"))
    .catch(() => toast("No se pudo copiar", "error"));
});

$("sign-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const result = await api("/api/sign", {
      method: "POST",
      body: JSON.stringify({ message: $("sign-message").value }),
    });
    $("signature-out").value = result.signature;
    toast("Mensaje firmado con la clave de la wallet", "success");
  } catch (error) {
    toast(error.message, "error");
  }
});

$("verify-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const output = $("verify-result");
  output.className = "verify-result";
  output.textContent = "Verificando…";
  try {
    const result = await api("/api/verify", {
      method: "POST",
      body: JSON.stringify({
        address: $("verify-address").value.trim(),
        message: $("verify-message").value,
        signature: $("verify-signature").value.trim(),
      }),
    });
    output.classList.add(result.valid ? "ok" : "bad");
    output.textContent = result.valid ? "Firma válida ✓" : "Firma inválida ✕";
  } catch (error) {
    output.classList.add("bad");
    output.textContent = error.message;
  }
});

$("backup-btn").addEventListener("click", async () => {
  const token = $("backup-token").value.trim();
  const output = $("backup-result");
  if (!token) { toast("Introduce el token de respaldo", "error"); return; }
  output.textContent = "Generando respaldo…";
  try {
    const response = await fetch("/api/backup", { headers: { "X-Backup-Token": token } });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || body.error || `HTTP ${response.status}`);
    }
    const blob = await response.blob();
    const digest = response.headers.get("X-Backup-SHA256") || "";
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `wallet-${state.config?.wallet_id || "rgh"}.dat`;
    link.click();
    URL.revokeObjectURL(link.href);
    output.textContent = `Respaldo descargado · sha256 ${digest.slice(0, 24)}…`;
    toast("Respaldo generado", "success");
  } catch (error) {
    output.textContent = "";
    toast(error.message, "error");
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") $("qr-modal").classList.add("hidden");
});

boot();
