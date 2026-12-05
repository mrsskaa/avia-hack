from typing import Protocol

import httpx

from ..config import Settings


class ChatClient(Protocol):
    async def complete(self, messages: list[dict], tools: list[dict]) -> dict: ...


class OpenAIChatClient:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def complete(self, messages: list[dict], tools: list[dict]) -> dict:
        body = {"model": self.model, "messages": messages, "max_tokens": 1024, "temperature": 0}
        if tools:
            body.update(tools=tools, tool_choice="auto")
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=False) as client:
            response = await client.post(
                self.url, headers={"Authorization": f"Bearer {self.api_key}"}, json=body,
            )
            response.raise_for_status()
            message = response.json()["choices"][0]["message"]
        if not isinstance(message, dict):
            raise ValueError("Invalid assistant message")
        return message


def build_client(settings: Settings) -> ChatClient | None:
    key = settings.llm_api_key.get_secret_value() if settings.llm_api_key else ""
    if not (key and settings.llm_base_url and settings.llm_model):
        return None
    return OpenAIChatClient(settings.llm_base_url, key, settings.llm_model, settings.llm_timeout_s)
