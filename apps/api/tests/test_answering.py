import pytest

from app.answering import answer
from app.config import Settings
from app.schemas import ChatRequest


@pytest.mark.asyncio
async def test_medication_answer_is_cautious_and_cited() -> None:
    response = await answer(
        ChatRequest(message="糖尿病患者适合吃什么药"),
        Settings(llm_provider="fake"),
    )
    assert response.risk == "yellow"
    assert response.sources
    assert any("医生" in action for action in response.actions)
    assert "不能只根据" in response.answer


@pytest.mark.asyncio
async def test_emergency_answer_does_not_call_normal_rag() -> None:
    response = await answer(
        ChatRequest(message="家人低血糖后意识不清，怎么办"),
        Settings(llm_provider="fake"),
    )
    assert response.risk == "red"
    assert response.mode == "refusal"
    assert response.sources == []
    assert any("120" in action for action in response.actions)


@pytest.mark.asyncio
async def test_follow_up_reuses_recent_topic() -> None:
    first = await answer(ChatRequest(message="二甲双胍有什么注意事项"), Settings(llm_provider="fake"))
    second = await answer(
        ChatRequest(message="那肾功能偏低呢", conversation_id=first.conversation_id),
        Settings(llm_provider="fake"),
    )
    assert second.conversation_id == first.conversation_id
    assert second.risk == "yellow"
    assert second.sources
