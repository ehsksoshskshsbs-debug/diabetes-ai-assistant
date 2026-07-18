"use client";

import { FormEvent, KeyboardEvent, useMemo, useState } from "react";

type Risk = "green" | "yellow" | "red" | "out_of_scope";
type Source = { id: string; organization: string; title: string; url: string; published_at: string; scope: string };
type AnswerPayload = {
  conversation_id: string;
  risk: Risk;
  mode: "faq" | "rag" | "refusal" | "fallback";
  answer: string;
  rationale: string;
  actions: string[];
  seek_care: string | null;
  sources: Source[];
  suggested_questions: string[];
  latency_ms: number;
};
type Message = { id: string; role: "assistant" | "user"; text: string; payload?: AnswerPayload };

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const INITIAL_MESSAGE: Message = {
  id: "welcome",
  role: "assistant",
  text: "你好，我是糖护问答。我可以解释成年 2 型糖尿病的饮食、运动、监测和常见用药知识，并为关键结论附上求证来源。\n\n我不会替医生诊断、开药或调整剂量。",
};
const DEFAULT_PROMPTS = ["糖尿病患者适合吃什么药？", "晚餐主食应该怎么搭配？", "复诊时需要带哪些血糖记录？"];

function riskLabel(risk: Risk) {
  if (risk === "red") return "高风险提醒";
  if (risk === "yellow") return "谨慎回答";
  if (risk === "out_of_scope") return "超出首版范围";
  return "健康科普";
}

export function ChatExperience() {
  const [messages, setMessages] = useState<Message[]>([INITIAL_MESSAGE]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const latestAnswer = useMemo(() => [...messages].reverse().find((message) => message.payload)?.payload, [messages]);

  async function submitQuestion(question: string) {
    const clean = question.trim();
    if (!clean || loading) return;
    setMessages((current) => [...current, { id: `user-${Date.now()}`, role: "user", text: clean }]);
    setInput("");
    setLoading(true);
    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: clean, conversation_id: conversationId }),
      });
      if (!response.ok) throw new Error("request failed");
      const payload = (await response.json()) as AnswerPayload;
      setConversationId(payload.conversation_id);
      setMessages((current) => [...current, { id: `assistant-${Date.now()}`, role: "assistant", text: payload.answer, payload }]);
    } catch {
      setMessages((current) => [...current, {
        id: `error-${Date.now()}`,
        role: "assistant",
        text: "当前无法连接知识核对服务，因此我不会生成医学结论。请稍后重试；如正在出现严重不适，请立即联系医生或拨打 120。",
      }]);
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(event: FormEvent) { event.preventDefault(); void submitQuestion(input); }
  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void submitQuestion(input); }
  }
  function resetConversation() { setConversationId(null); setMessages([INITIAL_MESSAGE]); setInput(""); }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">糖</div><div><h1>糖护问答</h1><p>可信来源 · 连续追问</p></div></div>
        <button className="new-chat" onClick={resetConversation}>＋ 开始新对话</button>
        <nav aria-label="功能导航">
          <div className="nav-label">问答服务</div>
          <div className="nav-list"><button className="nav-item active">健康问答</button><button className="nav-item">对话记录</button><button className="nav-item">我的健康档案</button></div>
        </nav>
        <div className="trust-card"><strong>服务范围</strong><p>首版仅面向已确诊的成年 2 型糖尿病患者及家属。不能替代医生诊断与处方。</p></div>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div className="scope-pill">已发布知识优先</div>
          <div className="top-actions"><button className="ghost-button">隐私与数据</button><button className="ghost-button">游客模式</button></div>
        </header>
        <div className="chat-layout">
          <section className="chat-panel" aria-label="糖尿病健康问答">
            <header className="chat-header"><h2>先核对来源，再回答问题</h2><p>你可以连续追问。系统会记住当前会话，但不会把模型推测写入健康档案。</p></header>
            <div className="messages" aria-live="polite">
              {messages.map((message) => (
                <div key={message.id}>
                  <div className={`message-row ${message.role}`}>
                    <div className="avatar">糖护</div>
                    <div className="message-bubble">
                      {message.payload && <div className="answer-meta"><span className={`meta-tag ${message.payload.risk}`}>{riskLabel(message.payload.risk)}</span><span className="meta-tag">{message.payload.mode === "rag" ? "受控 RAG" : "审核知识"}</span><span className="meta-tag">{Math.round(message.payload.latency_ms)}ms</span></div>}
                      <p>{message.text}</p>
                      {message.payload?.actions.length ? <div className="answer-section"><strong>现在可以做什么</strong><ul>{message.payload.actions.map((action) => <li key={action}>{action}</li>)}</ul></div> : null}
                      {message.payload?.seek_care ? <div className="answer-section"><strong>何时就医</strong><p>{message.payload.seek_care}</p></div> : null}
                    </div>
                  </div>
                  {message.payload?.suggested_questions.length ? <div className="quick-prompts">{message.payload.suggested_questions.map((question) => <button key={question} onClick={() => void submitQuestion(question)}>{question}</button>)}</div> : null}
                </div>
              ))}
              {messages.length === 1 && <div className="quick-prompts">{DEFAULT_PROMPTS.map((question) => <button key={question} onClick={() => void submitQuestion(question)}>{question}</button>)}</div>}
              {loading && <div className="message-row"><div className="avatar">糖护</div><div className="message-bubble"><div className="answer-meta"><span className="meta-tag">正在核对来源</span></div><div className="loading-dots" aria-label="正在生成"><span /><span /><span /></div></div></div>}
            </div>
            <form className="composer-wrap" onSubmit={onSubmit}>
              <div className="composer"><textarea value={input} onChange={(event) => setInput(event.target.value)} onKeyDown={onKeyDown} placeholder="例如：二甲双胍胃不舒服，需要注意什么？" aria-label="输入健康问题" rows={2} /><button className="send-button" type="submit" disabled={!input.trim() || loading} aria-label="发送问题">↑</button></div>
              <p className="composer-note">回答仅作健康科普；急症或用药调整请及时联系医生。</p>
            </form>
          </section>

          <aside className="evidence-panel" aria-label="回答求证来源">
            <h3>本轮求证来源</h3><p>医学关键结论只显示能够追溯到发布机构和原文的依据。</p>
            <div className="source-list">
              {latestAnswer?.sources.length ? latestAnswer.sources.map((source) => <a key={source.id} className="source-card" href={source.url} target="_blank" rel="noreferrer"><div className="source-org">{source.organization}</div><div className="source-title">{source.title}</div><div className="source-meta">{source.published_at}<br />{source.scope}</div></a>) : <div className="empty-sources">提出问题后，这里会显示本轮实际使用的来源。拒答和急症提示不会伪造引用。</div>}
            </div>
            <div className="capacity-card"><div className="capacity-line"><span>已审核知识</span><strong>6 条（演示）</strong></div><div className="capacity-line"><span>系统容量</span><strong>500,000+</strong></div><div className="capacity-bar"><span /></div><p className="capacity-note">容量不等于已发布数量，不为凑数复制医学内容。</p></div>
          </aside>
        </div>
      </section>
    </main>
  );
}
