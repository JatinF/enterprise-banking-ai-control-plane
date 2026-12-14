# language: Python 3.12, file: scripts/generate_azure_drawio_architecture.py
"""Generate an Azure-native architecture diagram in Draw.io (.drawio) and crisp SVG (.svg) formats."""

import html
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCH_DIR = ROOT / "docs" / "architecture"
ARCH_DIR.mkdir(parents=True, exist_ok=True)


def generate_azure_svg() -> str:
    # Azure-native palette
    azure_blue = "#0078D4"
    azure_dark = "#004578"
    azure_light = "#EFF6FC"
    vnet_stroke = "#106EBE"
    sec_orange = "#D83B01"
    data_teal = "#008272"
    gov_purple = "#5C2D91"

    zones = [
        # (x, y, w, h, stroke, fill, title, dashed)
        (30, 75, 1340, 120, "#004578", "#F3F2F1", "IDENTITY, EDGE &amp; ZERO-TRUST INGRESS (Microsoft Entra ID + Azure API Management + Front Door)", True),
        (30, 215, 860, 260, vnet_stroke, azure_light, "AZURE VIRTUAL NETWORK (VNet) — AKS Private Cluster &amp; AI Application Plane (Private Link Enabled)", True),
        (910, 215, 460, 260, azure_blue, "#E6F2FB", "AZURE AI SERVICES &amp; MULTI-LLM GATEWAY (Private Endpoints)", True),
        (30, 495, 860, 165, data_teal, "#F0FAF8", "AZURE ENTERPRISE DATA &amp; LAKEHOUSE PLANE (ADLS Gen2 · Databricks · AI Search · PostgreSQL)", True),
        (910, 495, 460, 165, gov_purple, "#F7F3FC", "AI GOVERNANCE &amp; MODEL RISK CONTROL PLANE (MRM · HITL · Audit)", True),
        (30, 680, 1340, 115, sec_orange, "#FFF8F6", "AZURE SECURITY, DEVSECOPS &amp; OBSERVABILITY PLANE (Key Vault · Managed Identity · Monitor · Terraform)", True),
    ]

    # (x, y, w, h, badge, badge_bg, title, subtitle)
    nodes = [
        # Edge / Ingress
        (55, 112, 230, 68, "USR", "#004578", "Enterprise Banking Users", "Ops · Risk · Compliance · Portal"),
        (335, 112, 260, 68, "EID", "#0078D4", "Microsoft Entra ID", "OIDC · RS256 JWKS · RBAC"),
        (645, 112, 290, 68, "APIM", "#0078D4", "Azure API Management", "Rate Limit · Quotas · WAF"),
        (985, 112, 360, 68, "SPA", "#106EBE", "Azure Static Web Apps / Portal", "React + TypeScript · 14 Governance Views"),
        # AKS / App Plane
        (55, 255, 250, 82, "AKS", "#0078D4", "FastAPI AI API Gateway", "Tenant Isolation · Idempotency · PII"),
        (335, 255, 250, 82, "RAG", "#0078D4", "Hybrid RAG Orchestrator", "BM25 + Vector · ACL · Abstention"),
        (615, 255, 250, 82, "IDP", "#0078D4", "Document IntelligenceSvc", "Extraction · Classification · Review"),
        (55, 365, 250, 82, "AML", "#0078D4", "Fraud Risk ML Engine", "Disjoint Splits · SHAP · Rules"),
        (335, 365, 250, 82, "AGT", "#5C2D91", "Agentic Orchestration", "Supervisor · LangGraph / SK"),
        (615, 365, 250, 82, "MCP", "#5C2D91", "Governed MCP Gateway", "12 Tools · Policy · HITL Gate"),
        # Azure AI Services
        (935, 255, 410, 62, "AOAI", "#0078D4", "Azure OpenAI Service (Private Endpoint)", "GPT-4o · Zero Data Retention · Restricted/Confidential"),
        (935, 330, 410, 58, "DOC", "#0078D4", "Azure AI Document Intelligence", "OCR · Layout · Financial Forms + Local Fallback"),
        (935, 400, 410, 58, "LLM", "#323130", "Multi-LLM Policy Router (Approved Only)", "Ollama (Local) · AWS Bedrock · Claude / Gemini / Mistral"),
        # Data Plane
        (55, 535, 195, 105, "AIS", "#008272", "Azure AI Search", "Vector + Semantic\nDocument ACLs"),
        (270, 535, 195, 105, "ADLS", "#008272", "ADLS Gen2 + Delta", "Bronze / Silver / Gold\nQuarantine Tables"),
        (485, 535, 195, 105, "DBX", "#008272", "Azure Databricks", "PySpark · MLflow\nOpenLineage"),
        (700, 535, 170, 105, "PG", "#008272", "PostgreSQL + Redis", "pgvector · Approvals\nAudit · Cache"),
        # Governance Plane
        (935, 535, 200, 105, "MRM", "#5C2D91", "Model Inventory", "Risk Tiers · Cards\nValidation Gates"),
        (1150, 535, 195, 105, "AUD", "#5C2D91", "HITL & Audit Chain", "SHA-256 Hash Log\nSingle-Use Digest"),
        # Security & Control Plane
        (55, 718, 295, 62, "AKV", "#D83B01", "Azure Key Vault & Managed Identity", "Zero Hardcoded Secrets · Private Link"),
        (375, 718, 295, 62, "MON", "#D83B01", "Azure Monitor & App Insights", "OpenTelemetry · Prometheus · SLOs"),
        (695, 718, 310, 62, "AZML", "#D83B01", "Azure Machine Learning & Evals", "200-Case LLMOps Gates · Model Registry"),
        (1030, 718, 315, 62, "IAC", "#323130", "Terraform · Helm · Argo CD · OPA", "GitHub Actions · Bandit · Gitleaks"),
    ]

    arrows = [
        (285, 146, 335, 146),
        (595, 146, 645, 146),
        (935, 146, 985, 146),
        (790, 180, 180, 255),
        (305, 296, 335, 296),
        (585, 296, 615, 296),
        (305, 406, 335, 406),
        (585, 406, 615, 406),
        (865, 406, 935, 428),
        (865, 296, 935, 286),
        (460, 337, 152, 535),
        (740, 447, 1245, 535),
    ]

    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 825" width="1400" height="825" font-family="Segoe UI, Inter, system-ui, -apple-system, sans-serif">',
        '  <defs>',
        '    <marker id="az-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        '      <path d="M 0 1 L 10 5 L 0 9 z" fill="#004578"/>',
        '    </marker>',
        '    <filter id="shadow" x="-2%" y="-2%" width="104%" height="108%">',
        '      <feDropShadow dx="0" dy="1" stdDeviation="1.5" flood-color="#000000" flood-opacity="0.08"/>',
        '    </filter>',
        '  </defs>',
        '  <rect width="1400" height="825" fill="#FFFFFF"/>',
        '  <rect x="0" y="0" width="1400" height="58" fill="#004578"/>',
        '  <text x="30" y="36" font-size="20" font-weight="700" fill="#FFFFFF">Enterprise Banking AI Control Plane — Azure Native Reference Architecture</text>',
        '  <text x="1150" y="35" font-size="12" font-weight="600" fill="#CDE6F7">Synthetic Data Only · Zero-Trust</text>',
    ]

    for x, y, w, h, stroke, fill, title, dashed in zones:
        dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
        lines.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.8"{dash_attr}/>'
        )
        lines.append(
            f'  <text x="{x + 14}" y="{y + 22}" font-size="11.5" font-weight="700" fill="{stroke}">{title}</text>'
        )

    for x, y, w, h, badge, badge_bg, title, subtitle in nodes:
        lines.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFFFF" stroke="#C8C6C4" stroke-width="1.2" filter="url(#shadow)"/>'
        )
        lines.append(
            f'  <rect x="{x + 10}" y="{y + 12}" width="40" height="24" rx="4" fill="{badge_bg}"/>'
        )
        lines.append(
            f'  <text x="{x + 30}" y="{y + 28}" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">{html.escape(badge)}</text>'
        )
        lines.append(
            f'  <text x="{x + 58}" y="{y + 28}" font-size="12.5" font-weight="700" fill="#201F1E">{html.escape(title)}</text>'
        )
        sub_lines = subtitle.split("\n")
        for idx, sub in enumerate(sub_lines):
            lines.append(
                f'  <text x="{x + 12}" y="{y + 52 + idx * 16}" font-size="11" fill="#605E5C">{html.escape(sub)}</text>'
            )

    for x1, y1, x2, y2 in arrows:
        lines.append(
            f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#004578" stroke-width="1.8" marker-end="url(#az-arrow)"/>'
        )

    lines.append("</svg>")
    return "\n".join(lines)


def generate_drawio_xml() -> str:
    return """<mxfile host="app.diagrams.net" agent="enterprise-banking-ai-control-plane" version="24.7.0">
  <diagram id="azure-banking-ai-arch" name="Azure Native Architecture">
    <mxGraphModel dx="1420" dy="840" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1400" pageHeight="850" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
        <mxCell id="zone-edge" value="Identity, Edge &amp; Zero-Trust Ingress (Microsoft Entra ID + Azure APIM)" style="rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor=#F3F2F1;strokeColor=#004578;verticalAlign=top;fontStyle=1;fontColor=#004578;" vertex="1" parent="1">
          <mxGeometry x="30" y="30" width="1340" height="120" as="geometry" />
        </mxCell>
        <mxCell id="n-entra" value="Microsoft Entra ID&#xa;(RS256 JWKS · RBAC)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#EFF6FC;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-edge">
          <mxGeometry x="40" y="40" width="240" height="60" as="geometry" />
        </mxCell>
        <mxCell id="n-apim" value="Azure API Management&#xa;(Rate Limit · WAF · Quotas)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#EFF6FC;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-edge">
          <mxGeometry x="340" y="40" width="260" height="60" as="geometry" />
        </mxCell>
        <mxCell id="n-portal" value="Azure Static Web Apps&#xa;(React + TS 14-View Portal)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#EFF6FC;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-edge">
          <mxGeometry x="660" y="40" width="260" height="60" as="geometry" />
        </mxCell>
        <mxCell id="zone-aks" value="Azure VNet — AKS Private Cluster &amp; Governed AI Application Plane" style="rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor=#EFF6FC;strokeColor=#106EBE;verticalAlign=top;fontStyle=1;fontColor=#106EBE;" vertex="1" parent="1">
          <mxGeometry x="30" y="170" width="860" height="240" as="geometry" />
        </mxCell>
        <mxCell id="n-api" value="FastAPI AI Gateway&#xa;(Tenant Isolation · PII)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-aks">
          <mxGeometry x="30" y="45" width="240" height="70" as="geometry" />
        </mxCell>
        <mxCell id="n-rag" value="Hybrid RAG Engine&#xa;(BM25 + Vector · ACL)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-aks">
          <mxGeometry x="310" y="45" width="240" height="70" as="geometry" />
        </mxCell>
        <mxCell id="n-mcp" value="Governed MCP Gateway&#xa;(12 Tools · HITL Approval)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#F7F3FC;strokeColor=#5C2D91;fontStyle=1;" vertex="1" parent="zone-aks">
          <mxGeometry x="590" y="45" width="240" height="70" as="geometry" />
        </mxCell>
        <mxCell id="n-fraud" value="Fraud Risk ML Engine&#xa;(Disjoint Splits · SHAP)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-aks">
          <mxGeometry x="30" y="140" width="240" height="70" as="geometry" />
        </mxCell>
        <mxCell id="n-idp" value="Document Intelligence&#xa;(Azure Doc Intel + Local)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-aks">
          <mxGeometry x="310" y="140" width="240" height="70" as="geometry" />
        </mxCell>
        <mxCell id="n-agents" value="Agentic Orchestration&#xa;(Supervisor · LangGraph/SK)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#F7F3FC;strokeColor=#5C2D91;fontStyle=1;" vertex="1" parent="zone-aks">
          <mxGeometry x="590" y="140" width="240" height="70" as="geometry" />
        </mxCell>
        <mxCell id="zone-ai" value="Azure AI Services &amp; Multi-LLM Gateway (Private Endpoints)" style="rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor=#E6F2FB;strokeColor=#0078D4;verticalAlign=top;fontStyle=1;fontColor=#0078D4;" vertex="1" parent="1">
          <mxGeometry x="910" y="170" width="460" height="240" as="geometry" />
        </mxCell>
        <mxCell id="n-aoai" value="Azure OpenAI Service (GPT-4o · Zero Data Retention)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-ai">
          <mxGeometry x="30" y="45" width="400" height="50" as="geometry" />
        </mxCell>
        <mxCell id="n-docintel" value="Azure AI Document Intelligence" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#0078D4;fontStyle=1;" vertex="1" parent="zone-ai">
          <mxGeometry x="30" y="110" width="400" height="45" as="geometry" />
        </mxCell>
        <mxCell id="n-multillm" value="Multi-LLM Policy Router (Ollama · Bedrock · Claude · Gemini)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#323130;fontStyle=1;" vertex="1" parent="zone-ai">
          <mxGeometry x="30" y="170" width="400" height="45" as="geometry" />
        </mxCell>
        <mxCell id="zone-data" value="Azure Enterprise Data &amp; Lakehouse Plane (AI Search · ADLS Gen2 · Databricks · PostgreSQL)" style="rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor=#F0FAF8;strokeColor=#008272;verticalAlign=top;fontStyle=1;fontColor=#008272;" vertex="1" parent="1">
          <mxGeometry x="30" y="430" width="860" height="140" as="geometry" />
        </mxCell>
        <mxCell id="zone-gov" value="AI Governance &amp; Model Risk Plane (MRM · HITL · SHA-256 Audit)" style="rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor=#F7F3FC;strokeColor=#5C2D91;verticalAlign=top;fontStyle=1;fontColor=#5C2D91;" vertex="1" parent="1">
          <mxGeometry x="910" y="430" width="460" height="140" as="geometry" />
        </mxCell>
        <mxCell id="zone-ctrl" value="Azure Security, DevSecOps &amp; Observability (Key Vault · Managed Identity · Azure Monitor · Azure ML · Terraform · OPA)" style="rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor=#FFF8F6;strokeColor=#D83B01;verticalAlign=top;fontStyle=1;fontColor=#D83B01;" vertex="1" parent="1">
          <mxGeometry x="30" y="590" width="1340" height="100" as="geometry" />
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""


def main() -> None:
    svg_content = generate_azure_svg()
    svg_path = ARCH_DIR / "azure-native-architecture.svg"
    svg_path.write_text(svg_content, encoding="utf-8")
    ET.parse(svg_path)  # Strictly validate XML

    drawio_path = ARCH_DIR / "azure-native-architecture.drawio"
    drawio_path.write_text(generate_drawio_xml(), encoding="utf-8")
    ET.parse(drawio_path)  # Strictly validate Draw.io XML
    print("Generated and XML-validated azure-native-architecture.svg and azure-native-architecture.drawio")


if __name__ == "__main__":
    main()
