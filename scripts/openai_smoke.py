from __future__ import annotations

import asyncio
import json

import httpx

from app.config import Settings
from app.knowledge import search
from app.llm import OpenAIResponsesProvider


async def main() -> None:
    settings = Settings(llm_provider="openai")
    provider = OpenAIResponsesProvider(settings)
    question = "请把已审核的血糖监测科普改写成一句通俗中文。"
    output = await provider.rewrite(question, search("血糖监测复诊"))
    print(json.dumps({"success": True, "model": settings.openai_model, "output_chars": len(output)}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except httpx.HTTPStatusError as error:
        payload = error.response.json()
        detail = payload.get("error", {}) if isinstance(payload, dict) else {}
        print(json.dumps({
            "success": False,
            "status": error.response.status_code,
            "type": detail.get("type"),
            "code": detail.get("code"),
            "message": detail.get("message"),
        }, ensure_ascii=False))
        raise SystemExit(1)
