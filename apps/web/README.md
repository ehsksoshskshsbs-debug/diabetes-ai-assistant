# 糖护问答 Web

面向中国大陆成年 2 型糖尿病患者与家属的中文健康科普问答界面。页面支持连续追问、风险标签、来源卡片、安全降级和移动端布局。

## 本地运行

需要 Node.js 22.13 或更高版本，并先启动仓库中的 FastAPI 服务。

```powershell
npm install
npm run dev
```

默认访问 `http://127.0.0.1:8000`。如需覆盖 API 地址，设置 `NEXT_PUBLIC_API_URL`。

## 验证

```powershell
npm test
npm run lint
```

`npm test` 会执行生产构建，并验证服务端渲染的产品文案、医学边界提示、容量标识、可访问标签和来源链接安全属性。

## 部署说明

`.openai/hosting.json` 保留 Sites 托管声明；D1、登录和示例目录是后续持久化与用户账户功能的脚手架，当前问答数据仍由独立 API 提供。生产部署前必须配置可公开访问的 API、HTTPS、审计存储和合规策略。
