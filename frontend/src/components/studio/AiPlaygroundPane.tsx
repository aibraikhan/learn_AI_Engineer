import React, { useEffect, useState } from 'react';
import { Loader2, Send } from 'lucide-react';
import { api } from '../../api/client';
import type { AIMode } from '../../types/api';

interface AiPlaygroundPaneProps {
  lessonId: string;
  aiMode: AIMode;
  onOpenAISettings: () => void;
}

export const AiPlaygroundPane: React.FC<AiPlaygroundPaneProps> = ({
  lessonId,
  aiMode,
  onOpenAISettings,
}) => {
  const [sysPrompt, setSysPrompt] = useState(
    'Ты опытный AI-инженер. Отвечай кратко, структурированно и строго по фактам.',
  );
  const [userPrompt, setUserPrompt] = useState(
    'Объясни в 3 пунктах, чем Hybrid RAG (BM25 + Dense + RRF) лучше обычного vector search.',
  );
  const [temperature, setTemperature] = useState(0.2);
  const [pgRunning, setPgRunning] = useState(false);
  const [pgOutput, setPgOutput] = useState<string | null>(null);
  const [pgMeta, setPgMeta] = useState<string | null>(null);
  const [pgError, setPgError] = useState<string | null>(null);

  useEffect(() => {
    setPgOutput(null);
    setPgMeta(null);
    setPgError(null);
  }, [lessonId]);

  const handleRunPlayground = async () => {
    if (pgRunning) return;
    setPgRunning(true);
    setPgError(null);
    setPgOutput(null);
    setPgMeta(null);
    try {
      const res = await api.runAIPlayground({
        system_prompt: sysPrompt,
        user_prompt: userPrompt,
        temperature,
      });
      if (res.error) {
        setPgError(res.error);
      } else {
        setPgOutput(
          res.output ?? res.response ?? res.reply ?? res.text ?? JSON.stringify(res, null, 2),
        );
        const parts = [
          res.mode ? `Движок: ${res.mode}` : null,
          res.model ? `Модель: ${res.model}` : null,
          typeof res.latency_ms === 'number' ? `${res.latency_ms} ms` : null,
        ].filter(Boolean);
        setPgMeta(parts.join(' · '));
      }
    } catch (err) {
      setPgError(err instanceof Error ? err.message : 'Ошибка AI Playground');
    } finally {
      setPgRunning(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[0.8125rem]">
        <span className="font-semibold text-[var(--text-primary)]">
          AI Playground (
          {aiMode === 'mock' ? 'Mock' : aiMode === 'gemini' ? 'Gemini AI Studio' : 'Local GGUF'})
        </span>
        <button
          type="button"
          onClick={onOpenAISettings}
          className="font-medium text-[var(--accent)] hover:underline cursor-pointer"
        >
          Настроить модель или ключ
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="space-y-3">
          <div>
            <label
              htmlFor="pg-system"
              className="block text-[0.8125rem] font-medium text-[var(--text-secondary)] mb-1"
            >
              System Prompt
            </label>
            <textarea
              id="pg-system"
              rows={2}
              value={sysPrompt}
              onChange={(e) => setSysPrompt(e.target.value)}
              className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] p-2.5 text-[0.8125rem] text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
            />
          </div>
          <div>
            <label
              htmlFor="pg-user"
              className="block text-[0.8125rem] font-medium text-[var(--text-secondary)] mb-1"
            >
              User Prompt
            </label>
            <textarea
              id="pg-user"
              rows={3}
              value={userPrompt}
              onChange={(e) => setUserPrompt(e.target.value)}
              className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] p-2.5 text-[0.8125rem] text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
            />
          </div>
          <div className="flex items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-[0.8125rem] text-[var(--text-secondary)] tabular-nums">
              <span className="font-mono">temp: {temperature.toFixed(1)}</span>
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={temperature}
                onChange={(e) => setTemperature(parseFloat(e.target.value))}
                className="cursor-pointer"
              />
            </label>
            <button
              type="button"
              disabled={pgRunning}
              onClick={handleRunPlayground}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent-fill)] px-3.5 py-2 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] hover:bg-[var(--accent-fill-hover)] disabled:opacity-60 cursor-pointer"
            >
              {pgRunning ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Send className="h-3.5 w-3.5" />
              )}
              <span>Отправить</span>
            </button>
          </div>
        </div>

        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] p-3.5 flex flex-col">
          <div className="mb-2 flex items-center justify-between text-[0.8125rem] text-[var(--text-muted)]">
            <span className="font-medium">Ответ модели</span>
            {pgMeta && <span className="font-mono">{pgMeta}</span>}
          </div>
          {pgError ? (
            <div className="text-[0.8125rem] text-[var(--danger-text)]">{pgError}</div>
          ) : pgOutput ? (
            <div className="flex-1 overflow-y-auto text-[0.9375rem] leading-relaxed text-[var(--text-primary)] whitespace-pre-wrap">
              {pgOutput}
            </div>
          ) : (
            <div className="flex-1 flex items-center justify-center text-[0.8125rem] text-[var(--text-muted)]">
              Запустите промпт, чтобы увидеть ответ {aiMode === 'mock' ? 'MockLLM' : 'LLM'}.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
