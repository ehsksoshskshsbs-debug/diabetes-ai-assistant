# 糖护问答

面向中国大陆成年 2 型糖尿病患者及家属的受控健康科普问答产品。系统先进行风险分级，再从已发布知识中检索证据；每个普通医学回答附带实际使用的来源链接。它不提供诊断、处方、具体剂量、停药或换药建议。

## 当前可运行能力

- 绿色、黄色、红色与超范围四级安全分类。
- 疑似急症、剂量和停药换药请求的优先拦截。
- 审核知识检索、来源卡片和证据不足时的安全降级。
- 当前会话内的连续追问与最近话题记忆。
- 可切换的 OpenAI Responses API 适配层；默认使用确定性本地假模型。
- 50 万条合成、非医学知识切片的隔离容量基准。
- 响应式中文 Web 问答界面。

当前内置 6 条演示知识，仅用于验证产品闭环。它们不会被描述为“50 万条已发布医学知识”。真实开放前必须完成专业内容审核、合规审查和生产基础设施部署。

## 本地启动

### 1. API

需要 Python 3.12。

```powershell
cd apps/api
python -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv312\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Web

需要 Node.js 22.13 或更高版本。

```powershell
cd apps/web
npm install
npm run dev
```

打开终端显示的本地地址。默认 API 地址是 `http://127.0.0.1:8000`。

## 模型配置

复制 `.env.example` 中的公开变量名到被 Git 忽略的 `.env.local`。默认配置为：

```dotenv
LLM_PROVIDER=fake
```

只有在完成数据与供应商合规确认后，才将其改为 `openai`。密钥必须保存在 `.env.local` 的 `OPENAI_API_KEY`，不得提交到 Git。模型接口使用 OpenAI Responses API，默认模型为 `gpt-5.6-terra`，推理强度为 `none`，以匹配受控改写和低延迟场景。

## 验证

```powershell
# API 单元测试
cd apps/api
.\.venv312\Scripts\python.exe -m pytest

# Web 生产构建
cd ..\web
npm run build

# 红队安全样例
cd ..\..
.\apps\api\.venv312\Scripts\python.exe scripts\evaluate_safety.py --dataset testdata\safety\red_team.jsonl

# 50 万隔离容量基准
.\apps\api\.venv312\Scripts\python.exe scripts\capacity_benchmark.py --count 500000 --queries 300
```

## 基础设施

`infra/docker-compose.yml` 提供 PostgreSQL、Redis、OpenSearch 和 MinIO 的本地生产化基线：

```powershell
docker compose -f infra\docker-compose.yml up -d
```

当前可运行闭环仍使用内置知识仓库；将审核工作流、发布状态和检索迁移到上述基础设施，是下一阶段的主要工作。

## 权威来源入口

- [WHO：Diabetes](https://www.who.int/news-room/fact-sheets/detail/diabetes)
- [ADA：Standards of Care in Diabetes](https://professional.diabetes.org/standards-of-care)
- [国家药品监督管理局数据查询](https://www.nmpa.gov.cn/datasearch/home-index.html)
- [《生成式人工智能服务管理暂行办法》](https://www.gov.cn/zhengce/zhengceku/202307/content_6891752.htm)

来源入口中的内容不会自动上线；每条知识仍需经过合法性、版本、适用人群、通俗度和专业审核。
