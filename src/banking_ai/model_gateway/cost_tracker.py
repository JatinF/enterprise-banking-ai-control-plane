# language: Python 3.12, file: src/banking_ai/model_gateway/cost_tracker.py
from pydantic import BaseModel

from banking_ai.core.enums import ProviderName
from banking_ai.model_gateway.policies import DEFAULT_PROVIDER_POLICIES


class UsageRecord(BaseModel):
    provider: ProviderName
    model: str
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    tenant_id: str


class CostTracker:
    def __init__(self) -> None:
        self._records: list[UsageRecord] = []

    def estimate_cost(self, provider: ProviderName, input_tokens: int, output_tokens: int) -> float:
        policy = DEFAULT_PROVIDER_POLICIES[provider]
        cost = (input_tokens / 1000.0) * policy.cost_per_1k_input_tokens + (
            output_tokens / 1000.0
        ) * policy.cost_per_1k_output_tokens
        return round(cost, 6)

    def record(
        self,
        *,
        provider: ProviderName,
        model: str,
        input_tokens: int,
        output_tokens: int,
        tenant_id: str,
    ) -> UsageRecord:
        cost = self.estimate_cost(provider, input_tokens, output_tokens)
        rec = UsageRecord(
            provider=provider,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            estimated_cost_usd=cost,
            tenant_id=tenant_id,
        )
        self._records.append(rec)
        return rec

    def total_cost_usd(self, tenant_id: str | None = None) -> float:
        records = self._records if tenant_id is None else [r for r in self._records if r.tenant_id == tenant_id]
        return round(sum(r.estimated_cost_usd for r in records), 6)

    def summary(self) -> dict[str, float | int]:
        return {
            "total_requests": len(self._records),
            "total_input_tokens": sum(r.input_tokens for r in self._records),
            "total_output_tokens": sum(r.output_tokens for r in self._records),
            "total_cost_usd": self.total_cost_usd(),
        }


cost_tracker = CostTracker()
