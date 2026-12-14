# language: Python 3.12, file: src/banking_ai/observability/telemetry.py
from prometheus_client import Counter, Histogram, generate_latest

API_REQUESTS_TOTAL = Counter(
    "banking_ai_api_requests_total",
    "Total API requests processed",
    ["method", "path", "status"],
)
API_REQUEST_LATENCY_SECONDS = Histogram(
    "banking_ai_api_request_latency_seconds",
    "API request latency in seconds",
    ["method", "path"],
)
LLM_TOKENS_TOTAL = Counter(
    "banking_ai_llm_tokens_total",
    "Total LLM tokens consumed",
    ["provider", "model", "direction"],
)
MCP_TOOL_CALLS_TOTAL = Counter(
    "banking_ai_mcp_tool_calls_total",
    "Total MCP tool executions",
    ["tool_name", "outcome"],
)


def render_prometheus_metrics() -> bytes:
    return generate_latest()
