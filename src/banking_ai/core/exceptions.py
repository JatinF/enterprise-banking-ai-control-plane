# language: Python 3.12, file: src/banking_ai/core/exceptions.py
class BankingAIError(Exception):
    """Base exception for the banking AI platform."""

    def __init__(self, message: str, code: str = "banking_ai_error", status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class AuthenticationError(BankingAIError):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, code="authentication_error", status_code=401)


class AuthorizationError(BankingAIError):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, code="authorization_error", status_code=403)


class PolicyViolationError(BankingAIError):
    def __init__(self, message: str = "Request violates security or data policy") -> None:
        super().__init__(message, code="policy_violation", status_code=403)


class ApprovalRequiredError(BankingAIError):
    def __init__(self, message: str, approval_id: str) -> None:
        super().__init__(message, code="approval_required", status_code=202)
        self.approval_id = approval_id


class ProviderUnavailableError(BankingAIError):
    def __init__(self, message: str = "No eligible LLM provider available") -> None:
        super().__init__(message, code="provider_unavailable", status_code=503)


class ValidationFailureError(BankingAIError):
    def __init__(self, message: str = "Validation failed") -> None:
        super().__init__(message, code="validation_failure", status_code=422)
