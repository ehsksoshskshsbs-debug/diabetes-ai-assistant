import json
from abc import ABC, abstractmethod

import httpx

from app.config import Settings
from app.knowledge import KnowledgeItem


class LLMProvider(ABC):
    @abstractmethod
    async def rewrite(self, question: str, evidence: list[KnowledgeItem]) -> str:
        raise NotImplementedError


class FakeLLMProvider(LLMProvider):
    async def rewrite(self, question: str, evidence: list[KnowledgeItem]) -> str:
        del question
        return " ".join(item.patient_summary for item in evidence)


class OpenAIResponsesProvider(LLMProvider):
    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        self._api_key = settings.openai_api_key
        self._model = settings.openai_model
        self._base_url = settings.openai_base_url.rstrip("/")

    async def rewrite(self, question: str, evidence: list[KnowledgeItem]) -> str:
        evidence_payload = [item.patient_summary for item in evidence]
        instructions = (
            "你是糖尿病患者科普内容编辑。只允许把给定的已审核结论改写得自然、通俗；"
            "不得增加医学事实、药名、剂量、诊断、停药或换药建议。输出一段中文纯文本。"
        )
        payload = {
            "model": self._model,
            "reasoning": {"effort": "none"},
            "text": {"verbosity": "low"},
            "store": False,
            "instructions": instructions,
            "input": json.dumps({"question": question, "approved_evidence": evidence_payload}, ensure_ascii=False),
        }
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.post(
                f"{self._base_url}/responses",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        output: list[str] = []
        for item in data.get("output", []):
            if item.get("type") != "message":
                continue
            for content in item.get("content", []):
                if content.get("type") == "output_text" and content.get("text"):
                    output.append(content["text"].strip())
        if not output:
            raise RuntimeError("OpenAI response contained no output text")
        return "\n".join(output)


def create_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider.lower() == "openai":
        return OpenAIResponsesProvider(settings)
    return FakeLLMProvider()
