#!/usr/bin/env python3
"""Archiva la corrida del workflow agéntico y elimina cualquier secreto.

Uso:
    python3 scripts/save_workflow_evidence.py <resultado.json>

El archivo de entrada es el valor devuelto por la herramienta `workflow`.
La salida queda en factory/evidence/workflow-run.json y un resumen legible en
factory/evidence/workflow-run.md.
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / "infra" / ".env"
OUT_JSON = ROOT / "factory" / "evidence" / "workflow-run.json"
OUT_MD = ROOT / "factory" / "evidence" / "workflow-run.md"


def secrets():
    values = []
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                value = line.split("=", 1)[1].strip()
                if len(value) >= 16:
                    values.append(value)
    return values


def sanitize(text):
    for secret in secrets():
        text = text.replace(secret, "[REDACTADO]")
    # Tokens hexadecimales largos que pudieran haberse colado.
    text = re.sub(r"\b[0-9a-f]{40,}\b", "[REDACTADO]", text)
    return text


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Uso: save_workflow_evidence.py <resultado.json>")
    raw = Path(sys.argv[1]).read_text(encoding="utf-8")
    data = json.loads(raw)

    sanitized = json.loads(sanitize(json.dumps(data, ensure_ascii=False)))
    sanitized["archived_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sanitized["source"] = "DeepSeek Harness workflow rgh-agentic-factory"

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(sanitized, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = [
        "# Corrida del workflow agéntico — Red RGH",
        "",
        "Archivada: **{}**".format(sanitized["archived_at"]),
        "",
        "Workflow: `{}`".format(sanitized.get("workflow", "—")),
        "",
    ]
    agents = sanitized.get("agents", {})
    for key, agent in agents.items():
        if not agent:
            continue
        lines += [
            "## {}".format(key),
            "",
            "- Gate: **{}**".format(agent.get("gate", agent.get("decision", "—"))),
            "- Resumen: {}".format(agent.get("summary", agent.get("rationale", ""))),
            "",
        ]
        findings = agent.get("findings") or []
        if findings:
            lines += ["| ID | Severidad | Hallazgo |", "| --- | --- | --- |"]
            for finding in findings:
                lines.append(
                    "| {} | {} | {} |".format(
                        finding.get("id", ""),
                        finding.get("severity", ""),
                        finding.get("title", ""),
                    )
                )
            lines.append("")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("[workflow] {}".format(OUT_JSON))
    print("[workflow] {}".format(OUT_MD))


if __name__ == "__main__":
    sys.exit(main())
