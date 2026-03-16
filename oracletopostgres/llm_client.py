import os
import json
from typing import Optional

class LLMClient:
    """
    Minimal, provider-agnostic LLM shim.
    By default, this returns None so the pipeline uses rule-based translation.
    To enable, implement `complete()` to call your provider (e.g., Azure OpenAI),
    and set env vars (or secrets) accordingly.
    """

    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None):
        self.provider = provider or os.getenv("LLM_PROVIDER", "none")
        self.model = model or os.getenv("LLM_MODEL", "none")

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> Optional[str]:
        if self.provider == "none":
            return None

        # EXAMPLE (pseudo): integrate with Azure OpenAI or other provider.
        # return azure_openai_completion(system_prompt, user_prompt, self.model, temperature)

        # For safety in this template:
        return None  # fallback to rules
