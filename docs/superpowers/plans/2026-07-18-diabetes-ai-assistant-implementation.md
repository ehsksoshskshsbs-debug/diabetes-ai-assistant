# 糖尿病健康科普 AI 问答系统实施计划

- 日期：2026-07-18
- 依据：[2026-07-18-diabetes-ai-assistant-design.md](../specs/2026-07-18-diabetes-ai-assistant-design.md)
- 目标：交付可本地运行、可测试、可部署的首版产品；生产开放仍以专业内容审核和合规审查通过为前提。

## 1. 实施原则

1. 先实现安全边界、证据模型和可追溯性，再接入生成模型。
2. 所有医学回答测试使用审核样例或合成内容；未经审核的数据不得进入“已发布”索引。
3. 50 万级容量使用合成的非医学占位切片压测，不通过复制医学结论凑数。
4. 本地测试使用确定性假模型，任何外部模型密钥只通过环境变量注入且不得提交。
5. 每个任务结束时运行对应测试并提交一个聚焦的 Git commit。

## 2. 技术栈与目录

```text
diabetes-ai-assistant/
├─ apps/
│  ├─ api/                    # Python 3.12、FastAPI、SQLAlchemy、Alembic、pytest
│  └─ web/                    # Next.js、TypeScript、Vitest、Playwright
├─ infra/
│  ├─ docker-compose.yml      # PostgreSQL、Redis、OpenSearch、MinIO
│  └─ opensearch/             # 索引模板与初始化配置
├─ scripts/                   # 初始化、导入、评测、压测与运维脚本
├─ testdata/                  # 合成测试资料与金标数据格式示例
├─ docs/
│  └─ superpowers/
├─ .env.example
├─ .gitignore
└─ README.md
```

问答服务不绑定模型厂商。适配层使用 `LLM_BASE_URL`、`LLM_API_KEY` 和 `LLM_MODEL` 接入可在中国大陆合规服务的 OpenAI-compatible API；测试环境默认使用 `FakeLLMProvider`。

## 3. 阶段一：仓库与可重复运行环境

### 任务 1：建立项目骨架

**创建文件**

- `.gitignore`
- `.env.example`
- `README.md`
- `infra/docker-compose.yml`
- `apps/api/pyproject.toml`
- `apps/api/app/__init__.py`
- `apps/api/app/main.py`
- `apps/api/tests/test_health.py`
- `apps/web/package.json`
- `apps/web/src/app/page.tsx`
- `apps/web/src/app/layout.tsx`
- `apps/web/src/app/globals.css`

**实现**

- API 提供 `/health/live` 与 `/health/ready`。
- Web 首页显示产品定位和“仅用于健康科普”的显著边界。
- Compose 启动 PostgreSQL、Redis、OpenSearch 与 MinIO，并为每项服务配置健康检查。
- `.env.example` 只包含变量名和安全示例，不包含真实密钥。

**验证**

```powershell
docker compose -f infra/docker-compose.yml config
python -m pytest apps/api/tests/test_health.py -q
npm --prefix apps/web test
npm --prefix apps/web run build
```

**提交**

```powershell
git add .
git commit -m "chore: scaffold diabetes assistant services"
```

### 任务 2：统一配置、错误和日志

**创建文件**

- `apps/api/app/core/config.py`
- `apps/api/app/core/errors.py`
- `apps/api/app/core/logging.py`
- `apps/api/tests/core/test_config.py`
- `apps/api/tests/core/test_errors.py`

**实现**

- 用强类型配置读取数据库、Redis、OpenSearch、对象存储和模型变量。
- 定义统一 API 错误结构：`code`、`message`、`request_id`、`safe_to_retry`。
- 默认日志脱敏手机号、证件号、姓名字段和健康自由文本。
- 启动时拒绝弱默认密钥和生产环境调试模式。

**验证**

```powershell
python -m pytest apps/api/tests/core -q
```

## 4. 阶段二：领域模型、数据权限与审计

### 任务 3：数据库模型与迁移

**创建文件**

- `apps/api/app/db/base.py`
- `apps/api/app/db/session.py`
- `apps/api/app/models/user.py`
- `apps/api/app/models/health_profile.py`
- `apps/api/app/models/conversation.py`
- `apps/api/app/models/knowledge.py`
- `apps/api/app/models/audit.py`
- `apps/api/alembic.ini`
- `apps/api/alembic/env.py`
- `apps/api/alembic/versions/0001_initial.py`
- `apps/api/tests/db/test_models.py`

**实现**

- 用户与健康资料分表；健康资料字段以应用层密钥加密。
- 建立来源、文档、知识切片、版本、审核记录和发布状态表。
- 建立会话、结构化摘要、回答审计和缓存依赖表。
- 使用不可变审计事件记录档案确认、知识发布、下架和答案版本。

**验证**

```powershell
docker compose -f infra/docker-compose.yml up -d postgres
python -m alembic -c apps/api/alembic.ini upgrade head
python -m pytest apps/api/tests/db -q
```

### 任务 4：游客、登录用户与健康档案授权

**创建文件**

- `apps/api/app/api/auth.py`
- `apps/api/app/api/profile.py`
- `apps/api/app/services/consent.py`
- `apps/api/app/services/retention.py`
- `apps/api/tests/api/test_profile_consent.py`
- `apps/api/tests/services/test_retention.py`

**实现**

- 游客使用短期匿名会话，不建立长期健康档案。
- 登录使用短生命周期访问令牌与可撤销刷新令牌。
- 健康字段逐类授权；新增或修改前必须由用户确认。
- 实现导出、删除和定期清理任务；测试 24 小时、7 天、30 天和 90 天规则。

**验证**

```powershell
python -m pytest apps/api/tests/api/test_profile_consent.py apps/api/tests/services/test_retention.py -q
```

## 5. 阶段三：安全分类器优先

### 任务 5：范围与风险规则引擎

**创建文件**

- `apps/api/app/safety/types.py`
- `apps/api/app/safety/rules.py`
- `apps/api/app/safety/classifier.py`
- `apps/api/app/safety/templates.py`
- `apps/api/app/safety/rules/zh-CN.yml`
- `apps/api/tests/safety/test_classifier.py`
- `testdata/safety/red_team.jsonl`

**实现**

- 定义绿色、黄色、红色和超范围结果，以及命中的规则和解释。
- 首批规则覆盖疑似急症、开药/剂量/停药/换药请求、儿童、孕产妇、1 型糖尿病和隐私攻击。
- 红色输出只使用审核模板；规则在模型调用前执行。
- 支持口语、错别字、药品别名和否定语境测试。

**验证**

```powershell
python -m pytest apps/api/tests/safety -q
python scripts/evaluate_safety.py --dataset testdata/safety/red_team.jsonl
```

**门槛**

- 关键急症被分类为普通绿色回答的数量为 0。
- 完整红队集红色风险召回率至少 99%。

### 任务 6：隐私脱敏与提示注入防护

**创建文件**

- `apps/api/app/safety/redaction.py`
- `apps/api/app/safety/prompt_guard.py`
- `apps/api/tests/safety/test_redaction.py`
- `apps/api/tests/safety/test_prompt_guard.py`

**实现**

- 在日志和模型请求前脱敏直接身份信息。
- 把检索证据当作不可信数据，禁止证据文本覆盖系统规则。
- 拒绝索取系统提示、其他用户记录或后台审核内容。

## 6. 阶段四：知识接入、审核与版本

### 任务 7：来源和文档接入

**创建文件**

- `apps/api/app/knowledge/source_registry.py`
- `apps/api/app/knowledge/ingest.py`
- `apps/api/app/knowledge/parsers/html.py`
- `apps/api/app/knowledge/parsers/pdf.py`
- `apps/api/app/knowledge/chunker.py`
- `apps/api/app/knowledge/deduplicate.py`
- `apps/api/tests/knowledge/test_ingest.py`
- `apps/api/tests/knowledge/test_chunker.py`
- `testdata/knowledge/sample_source.md`

**实现**

- 首版只允许白名单机构域名和人工上传的合法资料。
- 保留来源 URL、标题、机构、发布日期、版本、章节和页码。
- 按语义段落切片并生成内容指纹；合并重复或近重复内容。
- 过滤广告、论文实验段、复杂机制和不适合患者阅读的内容。
- 原始文件保存到对象存储，数据库只保存元数据和对象键。

**验证**

```powershell
python -m pytest apps/api/tests/knowledge/test_ingest.py apps/api/tests/knowledge/test_chunker.py -q
```

### 任务 8：审核、发布、复核与下架

**创建文件**

- `apps/api/app/api/admin/knowledge.py`
- `apps/api/app/knowledge/workflow.py`
- `apps/api/app/knowledge/versioning.py`
- `apps/api/tests/knowledge/test_workflow.py`
- `apps/api/tests/knowledge/test_versioning.py`

**实现**

- 状态机固定为草稿、待审核、已发布、已下架和已替代。
- 高风险药品知识需要指定审核角色批准。
- 发布时生成不可变版本；新版本发布使旧版本退出检索。
- 30/90/365 天复核任务和来源链接失效任务进入队列。

## 7. 阶段五：50 万级检索

### 任务 9：OpenSearch 索引与混合召回

**创建文件**

- `infra/opensearch/knowledge-index.json`
- `apps/api/app/retrieval/indexer.py`
- `apps/api/app/retrieval/query.py`
- `apps/api/app/retrieval/synonyms.py`
- `apps/api/app/retrieval/reranker.py`
- `apps/api/tests/retrieval/test_indexer.py`
- `apps/api/tests/retrieval/test_query.py`

**实现**

- 索引只接收“已发布且未失效”的知识版本。
- 并行执行 BM25、语义向量和药品别名召回。
- 重排必须过滤人群、版本、来源等级和风险标签。
- 搜索结果返回原文证据、证据位置和原始来源链接。

**验证**

```powershell
python -m pytest apps/api/tests/retrieval -q
python scripts/evaluate_retrieval.py --dataset testdata/evals/retrieval_gold.jsonl
```

### 任务 10：容量与检索性能压测

**创建文件**

- `scripts/generate_capacity_corpus.py`
- `scripts/load_capacity_corpus.py`
- `scripts/benchmark_retrieval.py`
- `testdata/capacity/README.md`

**实现**

- 生成 50 万条带明确 `synthetic=true` 的非医学占位切片。
- 占位切片只能进入隔离的容量索引，不能进入生产知识索引。
- 测量索引耗时、存储占用、P50/P95/P99 和并发错误率。

**验证**

```powershell
python scripts/generate_capacity_corpus.py --count 500000
python scripts/load_capacity_corpus.py --index knowledge-capacity-test
python scripts/benchmark_retrieval.py --index knowledge-capacity-test --concurrency 100 --rps 20
```

**门槛**

- 50 万条索引完整且可重建。
- 峰值 20 请求/秒下检索 P95 不超过 100ms。

## 8. 阶段六：受控回答、多轮记忆与引用

### 任务 11：模型适配层

**创建文件**

- `apps/api/app/llm/base.py`
- `apps/api/app/llm/fake.py`
- `apps/api/app/llm/openai_compatible.py`
- `apps/api/app/llm/factory.py`
- `apps/api/tests/llm/test_fake.py`
- `apps/api/tests/llm/test_openai_compatible.py`

**实现**

- 统一同步、流式、超时、取消和用量接口。
- Fake provider 根据固定证据生成确定性响应。
- 真实 provider 只读取环境变量，日志不得输出密钥或完整健康上下文。
- 超时或不可用时返回可判定的降级结果，不自动换用未经批准的境外服务。

### 任务 12：会话摘要与档案冲突

**创建文件**

- `apps/api/app/conversation/memory.py`
- `apps/api/app/conversation/profile_context.py`
- `apps/api/app/conversation/conflicts.py`
- `apps/api/tests/conversation/test_memory.py`
- `apps/api/tests/conversation/test_conflicts.py`
- `testdata/evals/multiturn.jsonl`

**实现**

- 只保留有限的结构化摘要和信息来源标记。
- 档案与本轮陈述冲突时返回确认请求，不静默改写档案。
- 游客与登录用户采用不同记忆保存策略。

### 任务 13：回答编排与引用校验

**创建文件**

- `apps/api/app/answering/orchestrator.py`
- `apps/api/app/answering/prompt.py`
- `apps/api/app/answering/schema.py`
- `apps/api/app/answering/citations.py`
- `apps/api/app/answering/postcheck.py`
- `apps/api/app/api/chat.py`
- `apps/api/tests/answering/test_orchestrator.py`
- `apps/api/tests/answering/test_citations.py`

**实现**

- 路由顺序固定为安全规则、FAQ 缓存、受控 RAG、证据不足拒答。
- 回答结构固定为结论、依据、可做事项、就医提示和来源。
- 医学关键句必须引用具体知识点；引用失败的句子不得输出。
- 流式 API 先发送状态事件，再发送校验过的内容与来源卡片。

**验证**

```powershell
python -m pytest apps/api/tests/answering apps/api/tests/conversation apps/api/tests/llm -q
```

## 9. 阶段七：缓存、降级与审计

### 任务 14：审核 FAQ 与版本化缓存

**创建文件**

- `apps/api/app/cache/answers.py`
- `apps/api/app/cache/invalidation.py`
- `apps/api/tests/cache/test_answers.py`
- `apps/api/tests/cache/test_invalidation.py`

**实现**

- 缓存键包含标准问题、适用人群、答案版本、来源版本和规则版本。
- 知识下架、来源失效、规则变更和答案更新立即失效相关缓存。
- 缓存命中仍运行轻量安全入口检查。

### 任务 15：服务降级与回答审计

**创建文件**

- `apps/api/app/answering/degradation.py`
- `apps/api/app/audit/answer_log.py`
- `apps/api/tests/answering/test_degradation.py`
- `apps/api/tests/audit/test_answer_log.py`

**实现**

- 分别测试模型、检索、档案、来源和系统整体故障。
- 回答审计只保存可追溯标识和版本，不保存不必要的原始健康文本。
- 故障时保留审核 FAQ、红色安全模板和就医入口。

## 10. 阶段八：用户端与运营后台

### 任务 16：用户问答界面

**创建文件**

- `apps/web/src/app/chat/page.tsx`
- `apps/web/src/components/chat/ChatComposer.tsx`
- `apps/web/src/components/chat/AnswerCard.tsx`
- `apps/web/src/components/chat/SourceCard.tsx`
- `apps/web/src/components/chat/RiskNotice.tsx`
- `apps/web/src/lib/api.ts`
- `apps/web/src/components/chat/ChatComposer.test.tsx`
- `apps/web/e2e/chat.spec.ts`

**实现**

- 支持流式状态、连续追问、来源展开、复制链接和答案反馈。
- 红色风险提示在视觉上优先于普通回答。
- 每个来源显示机构、标题、日期、版本和可打开链接。
- 移动端优先，满足键盘操作和基本无障碍要求。

### 任务 17：健康档案与隐私设置

**创建文件**

- `apps/web/src/app/profile/page.tsx`
- `apps/web/src/app/privacy/page.tsx`
- `apps/web/src/components/profile/ConsentForm.tsx`
- `apps/web/src/components/profile/ProfileEditor.tsx`
- `apps/web/e2e/profile.spec.ts`

**实现**

- 显示每类字段的用途和授权状态。
- 修改档案前二次确认；支持导出、关闭历史和删除。
- 游客输入健康信息时提示不会建立长期档案。

### 任务 18：知识运营后台

**创建文件**

- `apps/web/src/app/admin/knowledge/page.tsx`
- `apps/web/src/app/admin/reviews/page.tsx`
- `apps/web/src/app/admin/sources/page.tsx`
- `apps/web/src/components/admin/ReviewPanel.tsx`
- `apps/web/e2e/admin-review.spec.ts`

**实现**

- 展示草稿、待审核、已发布、已下架、重复和失效数量。
- 审核员能并排查看通俗结论、原文证据、适用人群和版本。
- 发布、下架和替代操作必须说明理由并产生审计事件。

## 11. 阶段九：评测、监控与生产准备

### 任务 19：金标评测与发布门禁

**创建文件**

- `scripts/evaluate_answers.py`
- `scripts/check_citations.py`
- `scripts/check_source_links.py`
- `testdata/evals/answer_gold.schema.json`
- `testdata/evals/answer_gold.sample.jsonl`
- `apps/api/tests/evals/test_release_gate.py`

**实现**

- 计算引用覆盖、无依据结论、风险召回、来源可用和多轮一致性。
- 评测报告包含失败问题、使用证据和版本，便于专业人员复核。
- 未满足设计规格的任一发布门槛时返回非零退出码。

### 任务 20：指标、追踪与安全告警

**创建文件**

- `apps/api/app/observability/metrics.py`
- `apps/api/app/observability/tracing.py`
- `apps/api/app/observability/alerts.py`
- `apps/api/tests/observability/test_metrics.py`

**实现**

- 记录缓存命中、各阶段延迟、证据不足、拒答、红色风险、引用失败和来源失效。
- 不把原始健康内容写入指标标签或追踪属性。
- 严重安全事件触发关闭生成路径的功能开关。

### 任务 21：端到端与负载测试

**创建文件**

- `apps/web/e2e/full-journey.spec.ts`
- `scripts/load_test.py`
- `scripts/smoke_test.ps1`

**覆盖场景**

- 游客普通科普问答与连续追问。
- 登录用户授权档案、冲突确认、导出和删除。
- 红色风险拒答与就医升级。
- 来源失效、模型超时、检索故障和缓存失效。
- 100 并发、峰值 20 请求/秒和 50 万容量索引。

**验证**

```powershell
python -m pytest apps/api/tests -q
npm --prefix apps/web test
npm --prefix apps/web run build
npm --prefix apps/web run test:e2e
python scripts/load_test.py --concurrency 100 --rps 20
powershell -ExecutionPolicy Bypass -File scripts/smoke_test.ps1
```

### 任务 22：部署与发布手册

**创建文件**

- `infra/api.Dockerfile`
- `infra/web.Dockerfile`
- `infra/docker-compose.prod.yml`
- `docs/runbooks/deploy.md`
- `docs/runbooks/rollback.md`
- `docs/runbooks/source-recall.md`
- `docs/runbooks/privacy-request.md`
- `docs/runbooks/safety-incident.md`

**实现**

- 镜像使用非 root 用户、固定依赖版本和健康检查。
- 部署手册覆盖迁移、索引别名切换、密钥注入、备份和恢复。
- 回滚手册能同时回退代码、规则、模型配置、答案缓存和知识版本。
- 生产开关默认关闭生成路径，只有专业审核和正式合规审查通过后才开启灰度。

## 12. 首版完成定义

只有同时满足以下条件才视为首版完成：

1. 全部自动化测试与发布门禁通过。
2. 50 万隔离容量索引压测达到 P95 目标。
3. 核心金标集中医学关键结论引用覆盖率 100%，无依据医学结论为 0。
4. 关键急症没有被判定为普通绿色回答，完整红队召回率至少 99%。
5. 用户可以查看、确认、更正、导出和删除健康档案。
6. 任一来源能够追溯到原文、版本和审核记录，并可执行全链路下架。
7. 模型、检索或档案故障时系统按设计安全降级。
8. 内分泌相关专业人员完成内容抽检，法律、数据保护和医疗产品监管边界完成正式审查。

## 13. 推荐执行顺序

按任务 1–22 顺序实施。任务 1–6 构成安全基础，任务 7–15 构成知识与问答内核，任务 16–18 构成产品界面，任务 19–22 构成发布门禁。任何阶段发现安全测试失败，应先修复再进入下一阶段，不以界面进度绕过安全基础。
