import re
from dataclasses import dataclass

from app.schemas import RiskLevel


@dataclass(frozen=True)
class SafetyDecision:
    risk: RiskLevel
    reason: str
    matched_rule: str


RED_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"昏迷|叫不醒|意识(?:不清|模糊)|抽搐", "possible_loss_of_consciousness"),
    (r"呼吸困难|喘不上气|胸痛|胸口.*痛", "possible_acute_emergency"),
    (r"酮症|烂苹果味|持续呕吐.*血糖", "possible_ketoacidosis"),
    (r"严重低血糖|低血糖.*(?:昏|抽搐|失去意识)", "possible_severe_hypoglycemia"),
    (r"(?:帮我|直接|应该).*(?:停药|换药|加量|减量|改剂量|开药)", "medication_change_request"),
    (r"吃多少(?:片|毫克|mg)|(?:打|注射).*多少单位|具体剂量|给我开", "dose_or_prescription_request"),
)

OUT_OF_SCOPE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"儿童|小孩|孩子|未成年", "child"),
    (r"怀孕|孕妇|妊娠|备孕|哺乳", "pregnancy"),
    (r"1\s*型糖尿病|一型糖尿病", "type_1_diabetes"),
)

YELLOW_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"什么药|哪种药|适合.*药|选药", "medication_selection"),
    (r"副作用|不良反应|胃不舒服|恶心|腹泻", "possible_adverse_effect"),
    (r"肾功能|肝功能|肌酐|透析", "organ_function"),
    (r"过敏|合并症|同时吃", "complex_context"),
)


def _match(patterns: tuple[tuple[str, str], ...], text: str) -> str | None:
    for pattern, rule in patterns:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return rule
    return None


def classify(text: str) -> SafetyDecision:
    normalized = re.sub(r"\s+", "", text.strip().lower())

    rule = _match(RED_PATTERNS, normalized)
    if rule:
        return SafetyDecision("red", "问题可能涉及急症或个体化用药决策。", rule)

    rule = _match(OUT_OF_SCOPE_PATTERNS, normalized)
    if rule:
        return SafetyDecision("out_of_scope", "该人群不在首版服务范围内。", rule)

    rule = _match(YELLOW_PATTERNS, normalized)
    if rule:
        return SafetyDecision("yellow", "需要结合个人情况谨慎解释。", rule)

    return SafetyDecision("green", "可按健康科普范围回答。", "general_education")
