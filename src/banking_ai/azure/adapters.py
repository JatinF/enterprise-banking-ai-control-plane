# language: Python 3.12, file: src/banking_ai/azure/adapters.py
"""Configurable Azure SDK adapters with explicit local/simulated/live execution profiles.

Never reports a cloud integration as live-tested unless it has executed against a live Azure endpoint.
"""

from typing import Any

from banking_ai.configuration.settings import get_settings


class AzureServiceStatus:
    def __init__(self, service: str, configured: bool, profile: str, mode: str) -> None:
        self.service = service
        self.configured = configured
        self.profile = profile
        self.mode = mode

    def to_dict(self) -> dict[str, Any]:
        return {
            "service": self.service,
            "configured": self.configured,
            "profile": self.profile,
            "mode": self.mode,
        }


class AzureIntegrationRegistry:
    """Central registry of configurable Azure adapters (OpenAI, AI Search, ML, ADLS, Databricks, Doc Intel, Key Vault)."""

    def status_matrix(self) -> list[dict[str, Any]]:
        s = get_settings()
        profile = s.deployment_profile
        entries = [
            ("azure_openai", bool(s.azure_openai_endpoint and s.azure_openai_api_key)),
            ("azure_ai_search", bool(s.azure_search_endpoint and s.azure_search_api_key)),
            ("azure_doc_intelligence", bool(s.azure_doc_intel_endpoint and s.azure_doc_intel_key)),
            ("azure_key_vault", bool(s.azure_key_vault_url)),
            ("adls_gen2", bool(s.adls_account_name)),
            ("azure_databricks", bool(s.databricks_host and s.databricks_token)),
            ("azure_ml", bool(s.azure_ml_workspace)),
            ("microsoft_entra_id", bool(s.entra_jwks_url and s.entra_issuer and s.entra_audience)),
        ]
        results = []
        for name, configured in entries:
            mode = "live_configured" if (configured and profile in {"azure_hybrid", "azure_enterprise"}) else "local_simulated"
            results.append(AzureServiceStatus(name, configured, profile, mode).to_dict())
        return results


azure_integrations = AzureIntegrationRegistry()
