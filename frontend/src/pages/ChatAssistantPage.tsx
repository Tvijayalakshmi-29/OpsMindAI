import React, { useEffect, useState } from 'react';
import { Bot, Brain, Send, ShieldAlert, User } from 'lucide-react';
import { api } from '../services/api';
import type { ChatMessage } from '../types';
import { LoadingSpinner } from '../components/common/Badges';
import { useToast } from '../components/common/ToastProvider';

const SUGGESTED_PROMPTS = [
  'Have we faced a HikariCP database connection timeout before?',
  'What fixed the previous database timeout?',
  'Which deployment caused similar checkout-service failures?',
  'What should I investigate first for SQLSTATE 40P01 deadlocks?',
  'What did we learn from the last incident?',
];

export function ChatAssistantPage() {
  const { pushToast } = useToast();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    api
      .getChatHistory()
      .then(setMessages)
      .catch(() => {})
      .finally(() => setLoadingHistory(false));
  }, []);

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (trimmed.length < 2 || sending) return;

    const optimisticUser: ChatMessage = {
      session_id: 'default',
      role: 'user',
      content: trimmed,
      recalled_memories: [],
      hindsight_used: false,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setInput('');
    setSending(true);

    try {
      const res = await api.sendChat(trimmed);
      const assistantMsg: ChatMessage = {
        session_id: res.session_id,
        role: 'assistant',
        content: res.reply,
        recalled_memories: res.recalled_memories,
        reflection_summary: res.reflection_summary,
        hindsight_used: res.hindsight_used,
        hindsight_error: res.hindsight_error,
        model_used: res.model_used,
        created_at: res.created_at,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Chat Request Failed',
        message: (err as Error).message,
      });
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  return (
    <div className="space-y-5 flex flex-col h-[calc(100vh-8.5rem)]">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">AI Incident Chat Assistant</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Ask questions grounded in Hindsight persistent memory (recall & reflect) + Groq reasoning.
        </p>
      </div>

      {/* Quick Prompts */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((q) => (
          <button
            key={q}
            type="button"
            disabled={sending}
            onClick={() => sendMessage(q)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-xs text-slate-700 dark:text-slate-300 hover:border-brand-500 hover:text-brand-500 transition-colors"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Chat Transcript */}
      <div className="flex-1 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 overflow-y-auto space-y-4">
        {loadingHistory && <LoadingSpinner label="Loading conversation..." />}
        {!loadingHistory && messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto space-y-2 text-slate-500 dark:text-slate-400">
            <Brain className="w-10 h-10 text-brand-500 opacity-80" />
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Ask OpsMind about past incidents & verified fixes
            </p>
            <p className="text-xs">
              Every query checks Hindsight memory via <code>arecall</code> and <code>areflect</code> before
              synthesizing an answer with Groq.
            </p>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={msg.id || idx}
            className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {msg.role === 'assistant' && (
              <div className="w-8 h-8 rounded-xl bg-brand-500/15 text-brand-500 flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4" />
              </div>
            )}
            <div
              className={`max-w-2xl rounded-2xl p-4 space-y-2.5 text-sm ${
                msg.role === 'user'
                  ? 'bg-brand-600 text-white'
                  : 'bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-200'
              }`}
            >
              <div className="whitespace-pre-wrap leading-relaxed">{msg.content}</div>

              {msg.role === 'assistant' && (
                <div className="pt-2 border-t border-slate-200 dark:border-slate-800 space-y-2 text-xs">
                  <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                    <span
                      className={`inline-flex items-center gap-1 font-semibold ${
                        msg.hindsight_used ? 'text-emerald-500' : 'text-amber-500'
                      }`}
                    >
                      <Brain className="w-3 h-3" />
                      {msg.hindsight_used
                        ? `Hindsight Recalled ${msg.recalled_memories.length} Memory Item(s)`
                        : 'Hindsight Unavailable'}
                    </span>
                    {msg.model_used && <span className="font-mono">• {msg.model_used}</span>}
                  </div>

                  {msg.hindsight_error && (
                    <div className="flex items-start gap-1.5 text-amber-500 text-[11px]">
                      <ShieldAlert className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                      <span>{msg.hindsight_error}</span>
                    </div>
                  )}

                  {msg.recalled_memories.length > 0 && (
                    <details className="rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-2.5">
                      <summary className="cursor-pointer font-semibold text-slate-700 dark:text-slate-300">
                        View {msg.recalled_memories.length} recalled Hindsight memory excerpt(s)
                      </summary>
                      <ul className="mt-2 space-y-1.5 text-slate-600 dark:text-slate-400">
                        {msg.recalled_memories.map((m, i) => (
                          <li key={m.memory_id || i} className="border-l-2 border-brand-500 pl-2">
                            {m.text}
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                </div>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-xl bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-300 flex items-center justify-center shrink-0">
                <User className="w-4 h-4" />
              </div>
            )}
          </div>
        ))}

        {sending && <LoadingSpinner label="Querying Hindsight & generating grounded response..." />}
      </div>

      {/* Input Bar */}
      <form onSubmit={handleSubmit} className="flex gap-3">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about past incidents, root causes, deployments, or verified fixes..."
          className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <button
          type="submit"
          disabled={sending || input.trim().length < 2}
          className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold"
        >
          <Send className="w-4 h-4" />
          Send
        </button>
      </form>
    </div>
  );
}
