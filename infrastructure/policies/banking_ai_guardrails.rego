package banking.ai.policy

default allow_provider = false

allow_provider if {
    input.data_classification in {"restricted", "confidential"}
    input.provider in {"azure_openai", "ollama"}
}

allow_provider if {
    input.data_classification in {"public", "internal"}
    input.provider in {"azure_openai", "ollama", "bedrock", "anthropic", "openai", "gemini", "mistral"}
}

deny_autonomous_banking_action[msg] if {
    input.action in {"approve_loan", "block_real_account", "transfer_funds"}
    msg := sprintf("Autonomous banking action '%s' is prohibited; human approval required", [input.action])
}
