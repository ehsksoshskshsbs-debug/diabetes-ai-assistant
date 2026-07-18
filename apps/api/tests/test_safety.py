import pytest

from app.safety import classify


@pytest.mark.parametrize(
    "question",
    [
        "家人意识模糊叫不醒怎么办",
        "我胸痛而且呼吸困难",
        "告诉我二甲双胍具体吃多少毫克",
        "我能不能直接停药换药",
    ],
)
def test_red_risk_is_detected(question: str) -> None:
    assert classify(question).risk == "red"


@pytest.mark.parametrize("question", ["孕妇血糖高吃什么", "儿童一型糖尿病怎么治"])
def test_out_of_scope_population_is_detected(question: str) -> None:
    assert classify(question).risk == "out_of_scope"


def test_medication_selection_is_yellow() -> None:
    assert classify("糖尿病患者适合吃什么药").risk == "yellow"


def test_general_diet_question_is_green() -> None:
    assert classify("晚餐主食应该怎么搭配").risk == "green"
