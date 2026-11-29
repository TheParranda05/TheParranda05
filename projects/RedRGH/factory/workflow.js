// Fábrica de software agéntica — Red RGH (MultiChain 2.3.3)
//
// Workflow ejecutable por DeepSeek Harness. Corre contra el repositorio y la
// red viva, en cinco pasos secuenciales para acotar el tiempo de cada agente.
// Los revisores son de solo lectura; QA ejecuta únicamente casos de prueba
// acotados con `timeout`. Cada salida se valida contra un esquema JSON.
//
// Requisitos previos: `make up`, `make demo`, `make verify`.

const ROOT = "."; // Ejecutar el harness desde la raíz del repositorio.

const findingSchema = {
  type: "object",
  additionalProperties: false,
  properties: {
    role: { type: "string" },
    summary: { type: "string" },
    gate: { type: "string", enum: ["GO", "NO-GO", "GO-CON-CONDICIONES"] },
    findings: {
      type: "array",
      items: {
        type: "object",
        additionalProperties: false,
        properties: {
          id: { type: "string" },
          severity: { type: "string", enum: ["critico", "alto", "medio", "bajo", "info"] },
          title: { type: "string" },
          evidence: { type: "string" },
          recommendation: { type: "string" }
        },
        required: ["id", "severity", "title", "evidence", "recommendation"]
      }
    },
    notes: { type: "array", items: { type: "string" } }
  },
  required: ["role", "summary", "gate", "findings", "notes"]
};

const acceptanceSchema = {
  type: "object",
  additionalProperties: false,
  properties: {
    role: { type: "string" },
    summary: { type: "string" },
    criteria: {
      type: "array",
      items: {
        type: "object",
        additionalProperties: false,
        properties: {
          id: { type: "string" },
          requirement: { type: "string" },
          status: { type: "string", enum: ["CUMPLE", "PARCIAL", "NO-CUMPLE"] },
          evidence: { type: "string" }
        },
        required: ["id", "requirement", "status", "evidence"]
      }
    },
    risks: { type: "array", items: { type: "string" } }
  },
  required: ["role", "summary", "criteria", "risks"]
};

const releaseSchema = {
  type: "object",
  additionalProperties: false,
  properties: {
    role: { type: "string" },
    decision: { type: "string", enum: ["GO", "NO-GO", "GO-CON-CONDICIONES"] },
    rationale: { type: "string" },
    conditions: { type: "array", items: { type: "string" } },
    residual_risks: { type: "array", items: { type: "string" } }
  },
  required: ["role", "decision", "rationale", "conditions", "residual_risks"]
};

phase("G0–G1 · Requisitos y arquitectura");

const product = await agent(
  "Eres el Product Owner de la fábrica RGH. Raíz: " + ROOT + ".\n" +
  "Lee SOLO estos archivos: README.md, factory/acceptance.md y evidence/INFORME-EVIDENCIAS.md. " +
  "No ejecutes comandos de shell, no modifiques archivos y no tardes más de 3 minutos.\n\n" +
  "La suite de aceptación reportó 12/12 comprobaciones en verde y la red está viva (5 nodos + " +
  "2 wallets). Construye la matriz R1–R12: estado CUMPLE/PARCIAL/NO-CUMPLE y evidencia citada " +
  "(aserción de verify.py o archivo). Señala riesgos de alcance. Responde con el JSON del esquema.",
  { label: "Product Owner", phase: "G0–G1", schema: acceptanceSchema }
);

const architecture = await agent(
  "Eres el Arquitecto Blockchain de la fábrica RGH. Raíz: " + ROOT + ".\n" +
  "Lee SOLO: infra/docker-compose.yml, scripts/join.sh y wallets/rghwallet/service.py. " +
  "No ejecutes comandos, no modifiques archivos y no tardes más de 3 minutos.\n\n" +
  "Datos verificados de la corrida: cadena rghchain; 5 nodos (node1 admin+minero, node2..5 mineros); " +
  "mining-diversity 0.4; target-block-time 5 s; anyone-can-* en false; wallets Alice/Bob como " +
  "nodos-wallet sin mine, con datadir y claves propias; activo RGH cerrado con 1.000.000 de unidades; " +
  "transferencia de 250.000 RGH confirmada.\n\n" +
  "Audita coherencia, liveness, separación de claves y límites de MultiChain (no hay SPV). " +
  "Emite hallazgos con severidad y recomendación. Devuelve el JSON del esquema.",
  { label: "Arquitecto Blockchain", phase: "G0–G1", schema: findingSchema }
);

phase("G2–G5 · Verificación adversarial");

const qa = await agent(
  "Eres QA adversarial de la fábrica RGH. Raíz: " + ROOT + ". No modifiques archivos ni ejecutes " +
  "make reset/up/down. No envíes transferencias válidas. Usa siempre `timeout 15` delante de cada " +
  "comando y registra el código HTTP observado. No tardes más de 5 minutos.\n\n" +
  "Antes de probar, lee la dirección de Alice desde runtime/state.json y sustitúyela por <ALICE> en los comandos.\n" +
  "Ejecuta:\n" +
  "1) timeout 15 curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8092/api/send -H 'content-type: application/json' -d '{\"to\":\"<ALICE>\",\"amount\":0.5}'\n" +
  "2) el mismo POST con amount 0, -1, 999999999999 y to 'invalida' (esperado 400)\n" +
  "3) timeout 15 curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8091/api/backup (esperado 403)\n" +
  "4) timeout 20 docker compose -f \"infra/docker-compose.yml\" exec -T node1 multichain-cli rghchain dumpprivkey <ALICE> (esperado error)\n" +
  "5) PYTHONPATH=wallets python3 -m unittest discover -s wallets/tests (esperado OK)\n\n" +
  "Clasifica hallazgos (crítico/alto/medio/bajo/info) con evidencia y recomendación. " +
  "Si un caso falla o no se puede ejecutar, dilo. Devuelve el JSON del esquema.",
  { label: "QA adversarial", phase: "G2–G5", schema: findingSchema }
);

const security = await agent(
  "Eres el Auditor de Seguridad de la fábrica RGH. Raíz: " + ROOT + ".\n" +
  "Lee SOLO: wallets/rghwallet/web.py, scripts/gen_secrets.py, infra/docker-compose.yml y .gitignore. " +
  "No ejecutes comandos, no imprimas secretos y no tardes más de 3 minutos.\n\n" +
  "Evalúa: secretos aleatorios por servicio y fuera de git; UI/RPC en loopback; token de respaldo; " +
  "validación de entradas; exposición de errores; rpcallowip=0.0.0.0/0 dentro de Docker; " +
  "contenedores root; wallet.dat sin cifrar; ausencia de TLS. Distingue mitigado, aceptado como " +
  "riesgo de laboratorio y abierto. Devuelve el JSON del esquema.",
  { label: "Seguridad", phase: "G2–G5", schema: findingSchema }
);

phase("G6 · Acta de release");

const release = await agent(
  "Eres el Release Manager de la fábrica RGH. Raíz: " + ROOT + ". No tardes más de 2 minutos.\n" +
  "Lee evidence/INFORME-EVIDENCIAS.md (12/12) y considera:\n\n" +
  "PRODUCT OWNER: " + JSON.stringify(product) + "\n\n" +
  "ARQUITECTO: " + JSON.stringify(architecture) + "\n\n" +
  "QA: " + JSON.stringify(qa) + "\n\n" +
  "SEGURIDAD: " + JSON.stringify(security) + "\n\n" +
  "Regla: un gate rojo o un hallazgo crítico/alto abierto bloquea el release. Emite GO, NO-GO o " +
  "GO-CON-CONDICIONES con justificación, condiciones y riesgos residuales. No inventes datos. " +
  "Devuelve el JSON del esquema.",
  { label: "Release Manager", phase: "G6", schema: releaseSchema }
);

log("Workflow completado: " + (release ? release.decision : "sin acta"));

return {
  workflow: "rgh-agentic-factory",
  executed_at: new Date().toISOString(),
  phases: ["G0–G1", "G2–G5", "G6"],
  agents: {
    product_owner: product,
    arquitecto: architecture,
    qa: qa,
    seguridad: security,
    release_manager: release
  }
};
