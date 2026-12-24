# language: Python 3.12, file: scripts/generate_azure_drawio_architecture.py
"""Generate an executive Azure-native architecture diagram with vector Azure service icons (SVG + Draw.io)."""

import html
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCH_DIR = ROOT / "docs" / "architecture"
ARCH_DIR.mkdir(parents=True, exist_ok=True)


def azure_icon_svg(icon_type: str, x: int, y: int) -> str:
    """Return crisp 32x32 vector Azure-style service icons positioned at (x, y)."""
    g = f'<g transform="translate({x},{y})">'
    if icon_type == "entra":
        # Microsoft Entra ID diamond + shield
        body = (
            '<polygon points="16,2 30,18 16,30 2,18" fill="url(#azBlue)"/>'
            '<polygon points="16,7 24,18 16,25 8,18" fill="#FFFFFF" opacity="0.9"/>'
            '<circle cx="16" cy="17" r="3" fill="#0078D4"/>'
        )
    elif icon_type == "apim":
        # Azure API Management cloud + arrows
        body = (
            '<path d="M8,24 H24 A6,6 0 0,0 24,12 A8,8 0 0,0 9,10 A5,5 0 0,0 8,24 Z" fill="url(#azBlue)"/>'
            '<path d="M11,17 H21 M18,14 L21,17 L18,20" stroke="#FFFFFF" stroke-width="2" fill="none" stroke-linecap="round"/>'
        )
    elif icon_type == "aks":
        # Azure Kubernetes Service hexagons
        body = (
            '<polygon points="16,2 27,8 27,20 16,26 5,20 5,8" fill="url(#azBlue)"/>'
            '<circle cx="16" cy="14" r="5" stroke="#FFFFFF" stroke-width="2" fill="none"/>'
            '<circle cx="16" cy="14" r="2" fill="#FFFFFF"/>'
        )
    elif icon_type == "openai":
        # Azure OpenAI neural hexagon + sparkle
        body = (
            '<rect x="2" y="2" width="28" height="28" rx="7" fill="url(#azCyan)"/>'
            '<circle cx="16" cy="16" r="7" stroke="#FFFFFF" stroke-width="2" fill="none"/>'
            '<path d="M16,6 V11 M16,21 V26 M6,16 H11 M21,16 H26" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'
        )
    elif icon_type == "search":
        # Azure AI Search lens + nodes
        body = (
            '<circle cx="13" cy="13" r="9" fill="url(#azTeal)"/>'
            '<circle cx="13" cy="13" r="5" fill="#FFFFFF" opacity="0.85"/>'
            '<line x1="20" y1="20" x2="29" y2="29" stroke="#008272" stroke-width="3.5" stroke-linecap="round"/>'
        )
    elif icon_type == "docintel":
        # Azure AI Document Intelligence page + scan line
        body = (
            '<rect x="5" y="2" width="22" height="28" rx="3" fill="url(#azBlue)"/>'
            '<line x1="9" y1="10" x2="23" y2="10" stroke="#FFFFFF" stroke-width="2"/>'
            '<line x1="9" y1="15" x2="23" y2="15" stroke="#50E6FF" stroke-width="2.5"/>'
            '<line x1="9" y1="21" x2="18" y2="21" stroke="#FFFFFF" stroke-width="2"/>'
        )
    elif icon_type == "adls":
        # ADLS Gen2 / Data Lake stacked storage
        body = (
            '<ellipse cx="16" cy="8" rx="12" ry="4.5" fill="#50E6FF"/>'
            '<path d="M4,8 V23 A12,4.5 0 0,0 28,23 V8" fill="url(#azTeal)"/>'
            '<ellipse cx="16" cy="15.5" rx="12" ry="3.5" fill="none" stroke="#FFFFFF" stroke-width="1.4" opacity="0.8"/>'
        )
    elif icon_type == "databricks":
        # Azure Databricks stacked chevrons
        body = (
            '<polygon points="16,3 29,10 16,17 3,10" fill="#FF3621"/>'
            '<polygon points="16,11 29,18 16,25 3,18" fill="#D83B01" opacity="0.9"/>'
            '<polygon points="16,18 29,25 16,31 3,25" fill="#A4262C" opacity="0.85"/>'
        )
    elif icon_type == "keyvault":
        # Azure Key Vault key inside circle
        body = (
            '<circle cx="16" cy="16" r="14" fill="url(#azOrange)"/>'
            '<circle cx="12" cy="15" r="4" stroke="#FFFFFF" stroke-width="2.2" fill="none"/>'
            '<path d="M16,15 H25 M22,15 V19 M25,15 V18" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>'
        )
    elif icon_type == "monitor":
        # Azure Monitor gauge / pulse
        body = (
            '<circle cx="16" cy="16" r="14" fill="url(#azBlue)"/>'
            '<polyline points="6,18 11,18 14,10 18,22 21,15 26,15" stroke="#FFFFFF" stroke-width="2.2" fill="none" stroke-linejoin="round"/>'
        )
    elif icon_type == "ml":
        # Azure Machine Learning flask
        body = (
            '<path d="M12,3 H20 V11 L28,26 A2,2 0 0,1 26,29 H6 A2,2 0 0,1 4,26 L12,11 Z" fill="url(#azPurple)"/>'
            '<path d="M9,22 H23 L26,27 H6 Z" fill="#50E6FF" opacity="0.85"/>'
        )
    elif icon_type == "gov":
        # Governance / Audit shield check
        body = (
            '<path d="M16,2 L28,7 V16 C28,23 22,28 16,30 C10,28 4,23 4,16 V7 Z" fill="url(#azPurple)"/>'
            '<polyline points="10,16 14,20 22,11" stroke="#FFFFFF" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    else:
        # Generic Azure App / Portal / Users
        body = (
            '<rect x="3" y="4" width="26" height="24" rx="4" fill="url(#azBlue)"/>'
            '<rect x="7" y="9" width="18" height="4" rx="1" fill="#FFFFFF" opacity="0.9"/>'
            '<rect x="7" y="16" width="8" height="8" rx="1" fill="#50E6FF"/>'
            '<rect x="17" y="16" width="8" height="8" rx="1" fill="#FFFFFF" opacity="0.7"/>'
        )
    return f"{g}{body}</g>"


def generate_azure_svg() -> str:
    zones = [
        (30, 75, 1340, 120, "#004578", "#F3F2F1", "IDENTITY, EDGE &amp; ZERO-TRUST INGRESS (Microsoft Entra ID · Azure API Management · Static Web Apps)"),
        (30, 215, 860, 260, "#106EBE", "#EFF6FC", "AZURE VIRTUAL NETWORK (VNet) — AKS Private Cluster &amp; Governed AI Application Plane (Private Link)"),
        (910, 215, 460, 260, "#0078D4", "#E6F2FB", "AZURE AI SERVICES &amp; MULTI-LLM GATEWAY (Private Endpoints)"),
        (30, 495, 860, 165, "#008272", "#F0FAF8", "AZURE ENTERPRISE DATA &amp; LAKEHOUSE PLANE (AI Search · ADLS Gen2 · Databricks · PostgreSQL)"),
        (910, 495, 460, 165, "#5C2D91", "#F7F3FC", "AI GOVERNANCE &amp; MODEL RISK CONTROL PLANE (MRM · HITL · Audit Chain)"),
        (30, 680, 1340, 115, "#D83B01", "#FFF8F6", "AZURE SECURITY, DEVSECOPS &amp; OBSERVABILITY PLANE (Key Vault · Azure Monitor · Azure ML · Terraform)"),
    ]

    # (x, y, w, h, icon_type, title, subtitle)
    nodes = [
        (55, 112, 240, 68, "app", "Enterprise Banking Users", "Ops · Risk · Compliance · Staff"),
        (340, 112, 260, 68, "entra", "Microsoft Entra ID", "OIDC · RS256 JWKS · RBAC"),
        (645, 112, 290, 68, "apim", "Azure API Management", "Rate Limit · Quotas · WAF"),
        (985, 112, 360, 68, "app", "Azure Static Web Apps", "React + TS · 14 Governance Views"),
        # AKS Plane
        (55, 255, 250, 82, "aks", "FastAPI AI API Gateway", "AKS · Tenant Isolation · PII"),
        (335, 255, 250, 82, "search", "Hybrid RAG Orchestrator", "BM25 + Vector · ACL · Abstain"),
        (615, 255, 250, 82, "docintel", "Document Intelligence", "Extraction · Classification"),
        (55, 365, 250, 82, "ml", "Fraud Risk ML Engine", "Disjoint Splits · SHAP · Rules"),
        (335, 365, 250, 82, "aks", "Agentic Orchestration", "Supervisor · LangGraph / SK"),
        (615, 365, 250, 82, "gov", "Governed MCP Gateway", "12 Tools · Policy · HITL Gate"),
        # Azure AI Services
        (935, 255, 410, 62, "openai", "Azure OpenAI Service (Private Endpoint)", "GPT-4o · Zero Data Retention · Restricted"),
        (935, 330, 410, 58, "docintel", "Azure AI Document Intelligence", "OCR · Layout · Financial Forms + Fallback"),
        (935, 400, 410, 58, "openai", "Multi-LLM Policy Router (Approved)", "Ollama (Local) · Bedrock · Claude / Gemini"),
        # Data Plane
        (55, 535, 195, 105, "search", "Azure AI Search", "Vector + Semantic\nDocument ACLs"),
        (270, 535, 195, 105, "adls", "ADLS Gen2 + Delta", "Bronze/Silver/Gold\nQuarantine Tables"),
        (485, 535, 195, 105, "databricks", "Azure Databricks", "PySpark · MLflow\nOpenLineage"),
        (700, 535, 170, 105, "adls", "PostgreSQL + Redis", "pgvector · Approvals\nAudit · Cache"),
        # Governance Plane
        (935, 535, 200, 105, "gov", "Model Inventory", "Risk Tiers · Cards\nValidation Gates"),
        (1150, 535, 195, 105, "gov", "HITL & Audit Chain", "SHA-256 Hash Log\nSingle-Use Digest"),
        # Control Plane
        (55, 718, 295, 62, "keyvault", "Azure Key Vault & Managed ID", "Zero Secrets · Private Link"),
        (375, 718, 295, 62, "monitor", "Azure Monitor & App Insights", "OpenTelemetry · Prometheus"),
        (695, 718, 310, 62, "ml", "Azure Machine Learning", "200-Case LLMOps Gates · MRM"),
        (1030, 718, 315, 62, "aks", "Terraform · Helm · Argo CD", "AKS · OPA · Bandit · Gitleaks"),
    ]

    arrows = [
        (295, 146, 340, 146),
        (600, 146, 645, 146),
        (935, 146, 985, 146),
        (305, 296, 335, 296),
        (585, 296, 615, 296),
        (305, 406, 335, 406),
        (585, 406, 615, 406),
        (865, 406, 935, 428),
        (865, 296, 935, 286),
    ]
    # Cross-zone links run through the gutters so they never cross a box or a zone title.
    routes = [
        "M790 180 V205 H37 V296 H55",  # API Management -> FastAPI gateway
        "M460 337 V351 H320 V485 H37 V587 H55",  # Hybrid RAG -> Azure AI Search
        "M740 447 V485 H1357 V587 H1345",  # MCP gateway -> HITL and audit chain
    ]

    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 825" width="1400" height="825" font-family="Segoe UI, Inter, system-ui, -apple-system, sans-serif" role="img">',
        "  <title>Enterprise Banking AI Control Plane: Azure native reference architecture</title>",
        '  <defs>',
        '    <linearGradient id="azBlue" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#0078D4"/><stop offset="100%" stop-color="#004578"/></linearGradient>',
        '    <linearGradient id="azCyan" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#50E6FF"/><stop offset="100%" stop-color="#0078D4"/></linearGradient>',
        '    <linearGradient id="azTeal" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#00B294"/><stop offset="100%" stop-color="#008272"/></linearGradient>',
        '    <linearGradient id="azPurple" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#8661C5"/><stop offset="100%" stop-color="#5C2D91"/></linearGradient>',
        '    <linearGradient id="azOrange" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#FFB900"/><stop offset="100%" stop-color="#D83B01"/></linearGradient>',
        '    <marker id="az-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#004578"/></marker>',
        '    <filter id="shadow" x="-2%" y="-2%" width="104%" height="108%"><feDropShadow dx="0" dy="1" stdDeviation="1.5" flood-color="#000000" flood-opacity="0.08"/></filter>',
        '  </defs>',
        '  <rect width="1400" height="825" fill="#FFFFFF"/>',
        '  <rect x="0" y="0" width="1400" height="58" fill="#004578"/>',
        '  <text x="30" y="36" font-size="20" font-weight="700" fill="#FFFFFF">Enterprise Banking AI Control Plane — Azure Native Reference Architecture</text>',
        '  <text x="1120" y="35" font-size="12" font-weight="600" fill="#CDE6F7">Azure Native Icons · Zero-Trust</text>',
    ]

    for x, y, w, h, stroke, fill, title in zones:
        lines.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.8" stroke-dasharray="6,4"/>'
        )
        lines.append(
            f'  <text x="{x + 14}" y="{y + 22}" font-size="11.5" font-weight="700" fill="{stroke}">{title}</text>'
        )

    for x, y, w, h, icon_type, title, subtitle in nodes:
        lines.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFFFF" stroke="#C8C6C4" stroke-width="1.2" filter="url(#shadow)"/>'
        )
        lines.append(f"  {azure_icon_svg(icon_type, x + 10, y + 10)}")
        lines.append(
            f'  <text x="{x + 50}" y="{y + 28}" font-size="12.5" font-weight="700" fill="#201F1E">{html.escape(title)}</text>'
        )
        sub_lines = subtitle.split("\n")
        # Short cards have no room under the icon, so the subtitle sits beside it.
        sx, sy = (x + 50, y + 46) if h < 80 else (x + 12, y + 56)
        for idx, sub in enumerate(sub_lines):
            lines.append(
                f'  <text x="{sx}" y="{sy + idx * 16}" font-size="11" fill="#605E5C">{html.escape(sub)}</text>'
            )

    for x1, y1, x2, y2 in arrows:
        lines.append(
            f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#004578" stroke-width="1.8" marker-end="url(#az-arrow)"/>'
        )

    for d in routes:
        lines.append(
            f'  <path d="{d}" fill="none" stroke="#004578" stroke-width="1.8" marker-end="url(#az-arrow)"/>'
        )

    lines.append("</svg>")
    return "\n".join(lines)


def main() -> None:
    svg_path = ARCH_DIR / "azure-native-architecture.svg"
    svg_path.write_text(generate_azure_svg(), encoding="utf-8")
    ET.parse(svg_path)
    print("Generated and XML-validated icon-rich azure-native-architecture.svg")


if __name__ == "__main__":
    main()
