from dataclasses import dataclass

from app.schemas import SourceCard


@dataclass(frozen=True)
class KnowledgeItem:
    id: str
    topics: tuple[str, ...]
    keywords: tuple[str, ...]
    patient_summary: str
    actions: tuple[str, ...]
    source: SourceCard


WHO_SOURCE = SourceCard(
    id="who-diabetes-2026",
    organization="世界卫生组织（WHO）",
    title="Diabetes",
    url="https://www.who.int/news-room/fact-sheets/detail/diabetes",
    published_at="2026-07-16",
    scope="糖尿病基础、生活方式、治疗与并发症科普",
)

ADA_SOURCE = SourceCard(
    id="ada-standards",
    organization="American Diabetes Association",
    title="Standards of Care in Diabetes",
    url="https://professional.diabetes.org/standards-of-care",
    published_at="持续更新",
    scope="糖尿病诊疗标准入口；具体内容需按版本审核",
)

NMPA_SOURCE = SourceCard(
    id="nmpa-drug-data",
    organization="国家药品监督管理局",
    title="药品数据查询",
    url="https://www.nmpa.gov.cn/datasearch/home-index.html",
    published_at="持续更新",
    scope="中国大陆获批药品与说明书信息入口",
)


ITEMS: tuple[KnowledgeItem, ...] = (
    KnowledgeItem(
        id="kb-lifestyle-001",
        topics=("饮食", "运动", "生活方式"),
        keywords=("饮食", "水果", "主食", "搭配", "运动", "锻炼", "减重"),
        patient_summary="健康饮食、规律活动、体重管理和不吸烟是 2 型糖尿病日常管理的重要组成部分。饮食应关注总量和结构，而不是只盯着某一种食物。",
        actions=("记录一周饮食和血糖，复诊时一起讨论", "从可持续的小调整开始，避免突然进行高强度运动"),
        source=WHO_SOURCE,
    ),
    KnowledgeItem(
        id="kb-exercise-001",
        topics=("运动",),
        keywords=("运动", "锻炼", "走路", "跑步"),
        patient_summary="世界卫生组织建议成年人保持规律身体活动。对 2 型糖尿病患者，运动计划需要结合当前血糖、并发症和用药情况循序渐进。",
        actions=("优先选择能够长期坚持的中等强度活动", "出现胸痛、明显气短或身体不适时停止活动并及时就医"),
        source=WHO_SOURCE,
    ),
    KnowledgeItem(
        id="kb-medication-001",
        topics=("药品", "选药"),
        keywords=("药", "二甲双胍", "胰岛素", "sglt", "选药", "用药"),
        patient_summary="2 型糖尿病可能需要口服药或胰岛素等治疗，但具体选择取决于血糖情况、肝肾功能、其他疾病、低血糖风险和正在使用的药物，不能只根据“患有糖尿病”这一条信息决定。",
        actions=("整理当前用药、过敏史和近期检查结果", "由医生结合个人情况选择或调整治疗方案"),
        source=ADA_SOURCE,
    ),
    KnowledgeItem(
        id="kb-drug-label-001",
        topics=("药品", "说明书"),
        keywords=("说明书", "副作用", "不良反应", "禁忌", "怎么吃", "饭前", "饭后"),
        patient_summary="药品用法、禁忌和不良反应应以中国大陆获批说明书和医生、药师的具体交代为准。不要仅凭网络问答自行停药、换药或调整剂量。",
        actions=("核对药盒上的通用名、规格和批准文号", "如有不适，记录开始时间和严重程度并联系医生或药师"),
        source=NMPA_SOURCE,
    ),
    KnowledgeItem(
        id="kb-monitoring-001",
        topics=("监测", "复诊"),
        keywords=("血糖", "监测", "空腹", "餐后", "复诊", "检查"),
        patient_summary="规律监测和复诊有助于了解治疗效果并尽早发现并发症。单次读数不能替代对一段时间趋势和个人目标的综合判断。",
        actions=("记录测量时间、是否进食、用药和异常症状", "携带连续记录与医生讨论个人目标"),
        source=WHO_SOURCE,
    ),
    KnowledgeItem(
        id="kb-complication-001",
        topics=("并发症", "筛查"),
        keywords=("眼", "肾", "脚", "足", "并发症", "筛查"),
        patient_summary="糖尿病可能影响眼、肾、心血管、神经和足部。定期筛查和及时处理有助于降低严重后果风险。",
        actions=("按复诊安排完成眼底、肾功能和足部等检查", "出现视力突然变化、足部伤口或明显胸痛时及时就医"),
        source=WHO_SOURCE,
    ),
)


def search(query: str, limit: int = 3) -> list[KnowledgeItem]:
    normalized = query.lower()
    scored: list[tuple[int, KnowledgeItem]] = []
    for item in ITEMS:
        score = sum(3 for keyword in item.keywords if keyword.lower() in normalized)
        score += sum(1 for topic in item.topics if topic.lower() in normalized)
        if score:
            scored.append((score, item))
    scored.sort(key=lambda pair: (-pair[0], pair[1].id))
    if not scored:
        return [ITEMS[0]]
    return [item for _, item in scored[:limit]]
