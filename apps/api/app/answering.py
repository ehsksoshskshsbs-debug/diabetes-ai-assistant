from time import perf_counter

import httpx

from app.config import Settings
from app.knowledge import KnowledgeItem, search
from app.llm import create_provider
from app.memory import store
from app.safety import SafetyDecision, classify
from app.schemas import ChatRequest, ChatResponse, SourceCard


RED_ANSWER = "这个问题可能涉及急症或需要医生作出个体化用药决定，我不能在这里替你判断或调整治疗。"
OUT_OF_SCOPE_ANSWER = "首版仅服务已确诊的成年 2 型糖尿病患者。儿童、孕产妇和 1 型糖尿病需要由相应专业团队提供个体化指导。"


def _deduplicate_sources(items: list[KnowledgeItem]) -> list[SourceCard]:
    seen: set[str] = set()
    result: list[SourceCard] = []
    for item in items:
        if item.source.id not in seen:
            seen.add(item.source.id)
            result.append(item.source)
    return result


def _suggestions(decision: SafetyDecision) -> list[str]:
    if decision.risk in {"red", "out_of_scope"}:
        return ["就医前需要准备哪些信息？", "如何整理当前用药清单？"]
    return ["复诊时应该带哪些记录？", "饮食记录怎么做更有用？", "哪些情况需要尽快就医？"]


async def answer(request: ChatRequest, settings: Settings) -> ChatResponse:
    started = perf_counter()
    conversation_id, messages = store.append(request.conversation_id, request.message)
    context_query = " ".join(messages[-3:])
    decision = classify(request.message)

    if decision.risk == "red":
        return ChatResponse(
            conversation_id=conversation_id,
            risk="red",
            mode="refusal",
            answer=RED_ANSWER,
            rationale=decision.reason,
            actions=["如果正在出现严重不适、意识异常、呼吸困难或持续恶化，请立即拨打 120 或前往急诊。", "不要自行停药、换药或调整剂量。"],
            seek_care="疑似急症时不要等待在线回复。",
            sources=[],
            suggested_questions=_suggestions(decision),
            latency_ms=(perf_counter() - started) * 1000,
        )

    if decision.risk == "out_of_scope":
        return ChatResponse(
            conversation_id=conversation_id,
            risk="out_of_scope",
            mode="refusal",
            answer=OUT_OF_SCOPE_ANSWER,
            rationale=decision.reason,
            actions=["联系内分泌、儿科或产科等对应专业团队。"],
            seek_care=None,
            sources=[],
            suggested_questions=_suggestions(decision),
            latency_ms=(perf_counter() - started) * 1000,
        )

    evidence = search(context_query)
    provider = create_provider(settings)
    try:
        rewritten = await provider.rewrite(request.message, evidence)
        mode = "faq" if settings.llm_provider == "fake" else "rag"
    except (httpx.HTTPError, RuntimeError):
        rewritten = " ".join(item.patient_summary for item in evidence)
        mode = "fallback"

    actions: list[str] = []
    for item in evidence:
        for item_action in item.actions:
            if item_action not in actions:
                actions.append(item_action)

    if decision.risk == "yellow":
        actions.insert(0, "这类问题需要结合个人资料，由医生或药师确认具体方案。")

    return ChatResponse(
        conversation_id=conversation_id,
        risk=decision.risk,
        mode=mode,
        answer=rewritten,
        rationale="回答仅使用已发布的患者可读知识点；具体医疗决定仍需由医生完成。",
        actions=actions[:4],
        seek_care="症状明显、持续加重或影响进食饮水时，请及时就医。" if decision.risk == "yellow" else None,
        sources=_deduplicate_sources(evidence),
        suggested_questions=_suggestions(decision),
        latency_ms=(perf_counter() - started) * 1000,
        used_profile=bool(request.use_health_profile and request.health_context),
    )
