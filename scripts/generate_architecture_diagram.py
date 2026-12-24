# language: Python 3.12, file: scripts/generate_architecture_diagram.py
"""Generate a detailed Excalidraw v2 architecture diagram and matching crisp SVG."""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCH_DIR = ROOT / "docs" / "architecture"
ARCH_DIR.mkdir(parents=True, exist_ok=True)


def make_excalidraw_rect(
    elem_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    stroke: str,
    bg: str,
    dashed: bool = False,
) -> dict:
    return {
        "id": elem_id,
        "type": "rectangle",
        "x": x,
        "y": y,
        "width": w,
        "height": h,
        "angle": 0,
        "strokeColor": stroke,
        "backgroundColor": bg,
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "dashed" if dashed else "solid",
        "roughness": 0,
        "opacity": 100,
        "roundness": {"type": 3},
        "seed": abs(hash(elem_id)) % 100000,
        "version": 1,
        "versionNonce": 1,
        "isDeleted": False,
        "groupIds": [],
        "boundElements": [],
    }


def make_excalidraw_text(
    elem_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    text: str,
    size: int = 14,
    color: str = "#0f172a",
) -> dict:
    return {
        "id": elem_id,
        "type": "text",
        "x": x,
        "y": y,
        "width": w,
        "height": h,
        "angle": 0,
        "strokeColor": color,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 1,
        "strokeStyle": "solid",
        "roughness": 0,
        "opacity": 100,
        "text": text,
        "fontSize": size,
        "fontFamily": 2,
        "textAlign": "left",
        "verticalAlign": "top",
        "seed": abs(hash(elem_id)) % 100000,
        "version": 1,
        "versionNonce": 1,
        "isDeleted": False,
        "groupIds": [],
        "boundElements": [],
    }


def make_excalidraw_arrow(elem_id: str, x: int, y: int, dx: int, dy: int, color: str = "#334155") -> dict:
    return {
        "id": elem_id,
        "type": "arrow",
        "x": x,
        "y": y,
        "width": abs(dx),
        "height": abs(dy),
        "angle": 0,
        "strokeColor": color,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "solid",
        "roughness": 0,
        "opacity": 100,
        "points": [[0, 0], [dx, dy]],
        "endArrowhead": "arrow",
        "startArrowhead": None,
        "seed": abs(hash(elem_id)) % 100000,
        "version": 1,
        "versionNonce": 1,
        "isDeleted": False,
        "groupIds": [],
        "boundElements": [],
    }


def build_architecture() -> None:
    elements: list[dict] = []

    # Title
    elements.append(
        make_excalidraw_text(
            "title",
            40,
            16,
            1100,
            34,
            "Enterprise Banking AI Control Plane — Reference Architecture (Azure + Local Profile)",
            size=22,
            color="#0b1f3a",
        )
    )

    # 4 Plane Containers
    planes = [
        ("plane-app", 40, 65, 1180, 390, "#1d4ed8", "#eff6ff", "APPLICATION PLANE — Governed AI Runtime & Multi-LLM Gateway"),
        ("plane-data", 40, 480, 1180, 130, "#0f766e", "#f0fdfa", "ENTERPRISE DATA PLANE — Hybrid Search, Medallion Lakehouse & Transactional State"),
        ("plane-gov", 40, 635, 1180, 130, "#b45309", "#fffbeb", "AI GOVERNANCE PLANE — Model Risk Management (MRM), HITL Approvals & Audit Chain"),
        ("plane-ctrl", 40, 790, 1180, 120, "#334155", "#f8fafc", "PLATFORM CONTROL PLANE — Azure Infrastructure, DevSecOps & Observability"),
    ]
    for _pid, x, y, w, h, stroke, bg, label in planes:
        elements.append(make_excalidraw_rect(_pid, x, y, w, h, stroke, bg, dashed=True))
        elements.append(make_excalidraw_text(f"{_pid}-lbl", x + 14, y + 10, w - 28, 22, label, size=14, color=stroke))

    # Application Plane boxes
    app_boxes = [
        ("b-users", 70, 105, 220, 68, "#1e40af", "#ffffff", "Enterprise Users\nOps · Risk · Compliance · Staff"),
        ("b-portal", 330, 105, 250, 68, "#1e40af", "#ffffff", "React + TypeScript Portal\n14 Views · Live API Metrics"),
        ("b-apim", 620, 105, 250, 68, "#1e40af", "#ffffff", "Azure APIM + Entra ID\nRS256 JWKS · RBAC · Rate Limit"),
        ("b-api", 910, 105, 280, 68, "#1d4ed8", "#dbeafe", "FastAPI AI API Gateway\nIdempotency · Correlation · PII"),
        ("b-rag", 70, 205, 350, 74, "#0369a1", "#ffffff", "Hybrid RAG Engine\nBM25 + Vector · ACL · Citations · Abstention"),
        ("b-idp", 455, 205, 350, 74, "#0369a1", "#ffffff", "Intelligent Document Processing\nAzure Doc Intel + Local Fallback · PII Redact"),
        ("b-fraud", 840, 205, 350, 74, "#0369a1", "#ffffff", "Fraud Detection & Risk ML\nDisjoint Splits · SHAP · Rules · Human Queue"),
        ("b-agents", 70, 310, 350, 74, "#4338ca", "#eef2ff", "Agentic AI Orchestration\nSupervisor + Knowledge/Compliance/Fraud"),
        ("b-mcp", 455, 310, 350, 74, "#6d28d9", "#f5f3ff", "Governed MCP Gateway\n12 Allowlisted Tools · Policy · HITL Gate"),
        ("b-llm", 840, 310, 350, 74, "#1d4ed8", "#dbeafe", "Multi-LLM Model Gateway\nAzure OpenAI · Ollama · Bedrock · Claude/Gemini"),
    ]

    # Data Plane boxes
    data_boxes = [
        ("d-search", 70, 520, 260, 70, "#0f766e", "#ffffff", "Azure AI Search / pgvector\nHybrid Vector + BM25 Index"),
        ("d-lake", 360, 520, 320, 70, "#0f766e", "#ffffff", "ADLS Gen2 · Databricks · Delta\nBronze / Silver / Gold / Quarantine"),
        ("d-pg", 710, 520, 230, 70, "#0f766e", "#ffffff", "PostgreSQL + SQLAlchemy\nApprovals · Audit · Inventory"),
        ("d-redis", 970, 520, 220, 70, "#0f766e", "#ffffff", "Redis & Event Hubs\nCache · Rate Limit · Streams"),
    ]

    # Governance Plane boxes
    gov_boxes = [
        ("g-mrm", 70, 675, 260, 70, "#b45309", "#ffffff", "Model Inventory & MRM\nRisk Tiers · Lifecycle · Cards"),
        ("g-val", 360, 675, 260, 70, "#b45309", "#ffffff", "200-Case LLMOps Evals\nRecall · Groundedness · Inject"),
        ("g-hitl", 650, 675, 255, 70, "#b45309", "#ffffff", "Maker-Checker HITL\nPayload Digest · Single-Use"),
        ("g-audit", 935, 675, 255, 70, "#b45309", "#ffffff", "Tamper-Evident Audit\nSHA-256 Hash-Chained Log"),
    ]

    # Control Plane boxes
    ctrl_boxes = [
        ("c-iac", 70, 828, 350, 64, "#334155", "#ffffff", "Terraform · AKS · Helm · Argo CD\nDev / Staging / Prod Profiles"),
        ("c-sec", 455, 828, 350, 64, "#334155", "#ffffff", "Key Vault · Managed Identity · OPA\nPrivate Link · Bandit · Gitleaks"),
        ("c-obs", 840, 828, 350, 64, "#334155", "#ffffff", "OpenTelemetry · Prometheus · MLflow\nAzure Monitor · Cost & Latency SLOs"),
    ]

    all_boxes = app_boxes + data_boxes + gov_boxes + ctrl_boxes
    for _bid, x, y, w, h, stroke, bg, text in all_boxes:
        elements.append(make_excalidraw_rect(_bid, x, y, w, h, stroke, bg))
        elements.append(make_excalidraw_text(f"{_bid}-t", x + 12, y + 12, w - 24, h - 20, text, size=13, color="#0f172a"))

    # Arrows
    arrows = [
        ("a1", 290, 139, 40, 0),
        ("a2", 580, 139, 40, 0),
        ("a3", 870, 139, 40, 0),
        ("a4", 420, 347, 35, 0),
        ("a5", 805, 347, 35, 0),
        ("a6", 245, 279, 0, 31),
        ("a7", 630, 279, 0, 31),
        ("a8", 1015, 279, 0, 31),
    ]
    for _aid, x, y, dx, dy in arrows:
        elements.append(make_excalidraw_arrow(_aid, x, y, dx, dy))

    excalidraw = {
        "type": "excalidraw",
        "version": 2,
        "source": "enterprise-banking-ai-control-plane",
        "elements": elements,
        "appState": {"viewBackgroundColor": "#ffffff", "gridSize": 20},
        "files": {},
    }
    (ARCH_DIR / "enterprise-banking-ai-platform.excalidraw").write_text(
        json.dumps(excalidraw, indent=2), encoding="utf-8"
    )

    # Generate crisp matching SVG
    svg_lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1260 940" width="1260" height="940" font-family="Inter, system-ui, -apple-system, sans-serif" role="img">',
        "  <title>Enterprise Banking AI Control Plane reference architecture</title>",
        '  <defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/></marker></defs>',
        '  <rect width="1260" height="940" fill="#ffffff"/>',
        '  <text x="40" y="40" font-size="21" font-weight="700" fill="#0b1f3a">Enterprise Banking AI Control Plane — Reference Architecture (Azure + Local Profile)</text>',
    ]
    for _pid, x, y, w, h, stroke, bg, label in planes:
        svg_lines.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{bg}" stroke="{stroke}" stroke-width="2" stroke-dasharray="6,4"/>'
        )
        svg_lines.append(
            f'  <text x="{x + 14}" y="{y + 24}" font-size="13" font-weight="700" fill="{stroke}">{html.escape(label)}</text>'
        )

    for _bid, x, y, w, h, stroke, bg, text in all_boxes:
        svg_lines.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{bg}" stroke="{stroke}" stroke-width="1.8"/>'
        )
        lines = text.split("\n")
        svg_lines.append(
            f'  <text x="{x + 14}" y="{y + 26}" font-size="13" font-weight="700" fill="#0f172a">{html.escape(lines[0])}</text>'
        )
        if len(lines) > 1:
            svg_lines.append(
                f'  <text x="{x + 14}" y="{y + 46}" font-size="11.5" fill="#475569">{html.escape(lines[1])}</text>'
            )

    for _aid, x, y, dx, dy in arrows:
        svg_lines.append(
            f'  <line x1="{x}" y1="{y}" x2="{x + dx}" y2="{y + dy}" stroke="#334155" stroke-width="2" marker-end="url(#arrow)"/>'
        )

    svg_lines.append("</svg>")
    (ARCH_DIR / "enterprise-banking-ai-platform.svg").write_text("\n".join(svg_lines), encoding="utf-8")
    print("Generated Excalidraw and SVG architecture diagrams.")


if __name__ == "__main__":
    build_architecture()
