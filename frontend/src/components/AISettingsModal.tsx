import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Eye,
  EyeOff,
  Loader2,
  Save,
  Wifi,
  XCircle,
} from 'lucide-react';
import { api } from '../api/client';
import type { AIMode, AISettings, AITestResponse } from '../types/api';
import { ModalDialog } from './ModalDialog';

interface AISettingsModalProps {
  onClose: () => void;
  onSaved: () => void;
}

const DEFAULT_SETTINGS: AISettings = {
  mode: 'mock',
  gemini_api_key: '',
  gemini_api_key_masked: '',
  has_gemini_key: false,
  clear_gemini_key: false,
  gemini_model: 'gemini-2.5-flash',
  local_base_url: 'http://localhost:8080/v1',
  local_model: 'Qwen4-35B-A3B-GGUF',
};

export const AISettingsModal: React.FC<AISettingsModalProps> = ({ onClose, onSaved }) => {
  const [settings, setSettings] = useState<AISettings>(DEFAULT_SETTINGS);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [showKey, setShowKey] = useState(false);
  const [testResult, setTestResult] = useState<AITestResponse | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getAISettings()
      .then((res) => {
        if (active) {
          setSettings({
            mode: res.mode ?? 'mock',
            gemini_api_key: '',
            gemini_api_key_masked: res.gemini_api_key_masked ?? '',
            has_gemini_key: Boolean(res.has_gemini_key),
            clear_gemini_key: false,
            gemini_model: res.gemini_model || 'gemini-2.5-flash',
            local_base_url: res.local_base_url || 'http://localhost:8080/v1',
            local_model: res.local_model || 'Qwen4-35B-A3B-GGUF',
          });
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : 'Ошибка загрузки настроек AI');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    setStatusMsg(null);
    try {
      const saved = await api.saveAISettings(settings);
      setSettings((prev) => ({
        ...prev,
        gemini_api_key: '',
        gemini_api_key_masked: saved.gemini_api_key_masked ?? '',
        has_gemini_key: Boolean(saved.has_gemini_key),
        clear_gemini_key: false,
      }));
      setStatusMsg('Настройки AI-движка сохранены.');
      onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось сохранить настройки');
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setTesting(true);
    setError(null);
    setTestResult(null);
    try {
      await api.saveAISettings(settings);
      onSaved();
      const res = await api.testAISettings();
      setTestResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка тестирования подключения');
    } finally {
      setTesting(false);
    }
  };

  const modeCards: { id: AIMode; title: string; desc: string; note: string }[] = [
    {
      id: 'mock',
      title: 'Mock (Offline)',
      desc: 'Детерминированный локальный движок для модулей M1–M9 и автотестов без интернета.',
      note: 'Бесплатно · без настроек',
    },
    {
      id: 'gemini',
      title: 'Google AI Studio (Gemini)',
      desc: 'Облачный API с бесплатным тарифом для живых экспериментов в модулях M10–M15.',
      note: 'Free Tier API Key',
    },
    {
      id: 'local_gguf',
      title: 'Local HuggingFace GGUF',
      desc: 'Локальный сервер llama.cpp или Ollama (OpenAI-совместимый /v1).',
      note: 'llama-server / Ollama',
    },
  ];

  return (
    <ModalDialog
      title="AI-движок и подключение моделей (M10–M15)"
      subtitle="Для M1–M9 ключи не нужны. В M10+ можно подключить Gemini AI Studio или локальный GGUF."
      maxWidthClass="max-w-4xl"
      onClose={onClose}
      footer={
        <>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] cursor-pointer"
          >
            Закрыть
          </button>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              disabled={testing || loading}
              onClick={handleTest}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] disabled:opacity-50 cursor-pointer"
            >
              {testing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Wifi className="h-3.5 w-3.5 text-[var(--accent)]" />}
              <span>Проверить подключение</span>
            </button>
            <button
              type="button"
              disabled={saving || loading}
              onClick={handleSave}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent-fill)] px-4 py-2 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] hover:bg-[var(--accent-fill-hover)] disabled:opacity-50 cursor-pointer"
            >
              {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
              <span>Сохранить</span>
            </button>
          </div>
        </>
      }
    >
      {loading ? (
        <div className="flex items-center justify-center py-12 gap-2 text-[0.9375rem] text-[var(--text-muted)]">
          <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
          <span>Читаю конфигурацию AI...</span>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Segmented Radiogroup Selector */}
          <fieldset className="grid grid-cols-1 md:grid-cols-3 rounded-lg border border-[var(--border-subtle)] divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)] overflow-hidden">
            <legend className="sr-only">Режим работы AI-движка</legend>
            {modeCards.map((card) => {
              const active = settings.mode === card.id;
              return (
                <label
                  key={card.id}
                  className={`flex flex-col justify-between p-4 cursor-pointer transition-colors duration-150 ${
                    active ? 'bg-[var(--accent-soft)]' : 'bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)]'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                        {card.title}
                      </span>
                      <input
                        type="radio"
                        name="ai_mode"
                        value={card.id}
                        checked={active}
                        onChange={() => setSettings((s) => ({ ...s, mode: card.id }))}
                        className="h-4 w-4 cursor-pointer"
                      />
                    </div>
                    <p className="mt-1.5 text-[0.8125rem] leading-relaxed text-[var(--text-secondary)]">
                      {card.desc}
                    </p>
                  </div>
                  <div className="mt-2.5 text-[0.8125rem] font-mono text-[var(--text-muted)]">
                    {card.note}
                  </div>
                </label>
              );
            })}
          </fieldset>

          {/* Dynamic Settings Area */}
          <div className="space-y-4">
            {settings.mode === 'mock' && (
              <p className="text-[0.9375rem] text-[var(--text-secondary)]">
                Активен детерминированный режим Mock: все практические уроки и все проекты модулей проверяются локально без расхода токенов и без внешних ключей.
              </p>
            )}

            {settings.mode === 'gemini' && (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="gemini-key"
                    className="block text-[0.8125rem] font-medium text-[var(--text-primary)] mb-1.5"
                  >
                    Gemini API Key (Google AI Studio)
                  </label>
                  <div className="relative">
                    <input
                      id="gemini-key"
                      type={showKey ? 'text' : 'password'}
                      value={settings.gemini_api_key}
                      onChange={(e) =>
                        setSettings((s) => ({ ...s, gemini_api_key: e.target.value }))
                      }
                      placeholder={
                        settings.has_gemini_key && settings.gemini_api_key_masked
                          ? `Сохранён: ${settings.gemini_api_key_masked}`
                          : 'AIzaSy...'
                      }
                      className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-2 pr-9 font-mono text-[0.8125rem] text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                    />
                    <button
                      type="button"
                      aria-label={showKey ? 'Скрыть ключ' : 'Показать ключ'}
                      onClick={() => setShowKey((v) => !v)}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer"
                    >
                      {showKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                  {settings.has_gemini_key && (
                    <div className="mt-1.5 flex items-center justify-between text-[0.8125rem] text-[var(--text-muted)]">
                      <span>Ключ зашифрованно скрыт на сервере</span>
                      <label className="inline-flex items-center gap-1.5 cursor-pointer text-[var(--danger-text)]">
                        <input
                          type="checkbox"
                          checked={Boolean(settings.clear_gemini_key)}
                          onChange={(e) =>
                            setSettings((s) => ({ ...s, clear_gemini_key: e.target.checked }))
                          }
                        />
                        <span>Удалить ключ</span>
                      </label>
                    </div>
                  )}
                </div>
                <div>
                  <label
                    htmlFor="gemini-model"
                    className="block text-[0.8125rem] font-medium text-[var(--text-primary)] mb-1.5"
                  >
                    Модель Gemini
                  </label>
                  <input
                    id="gemini-model"
                    type="text"
                    value={settings.gemini_model}
                    onChange={(e) =>
                      setSettings((s) => ({ ...s, gemini_model: e.target.value }))
                    }
                    placeholder="gemini-2.5-flash"
                    className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-2 font-mono text-[0.8125rem] text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                  />
                </div>
              </div>
            )}

            {settings.mode === 'local_gguf' && (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="local-url"
                    className="block text-[0.8125rem] font-medium text-[var(--text-primary)] mb-1.5"
                  >
                    Base URL (OpenAI-совместимый /v1)
                  </label>
                  <input
                    id="local-url"
                    type="text"
                    value={settings.local_base_url}
                    onChange={(e) =>
                      setSettings((s) => ({ ...s, local_base_url: e.target.value }))
                    }
                    placeholder="http://localhost:8080/v1"
                    className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-2 font-mono text-[0.8125rem] text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                  />
                </div>
                <div>
                  <label
                    htmlFor="local-model"
                    className="block text-[0.8125rem] font-medium text-[var(--text-primary)] mb-1.5"
                  >
                    Имя модели / GGUF ID
                  </label>
                  <input
                    id="local-model"
                    type="text"
                    value={settings.local_model}
                    onChange={(e) =>
                      setSettings((s) => ({ ...s, local_model: e.target.value }))
                    }
                    placeholder="Qwen4-35B-A3B-GGUF"
                    className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-2 font-mono text-[0.8125rem] text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                  />
                </div>
              </div>
            )}

            {statusMsg && (
              <div className="flex items-center gap-2 rounded-lg border border-[var(--success-border)] bg-[var(--success-bg)] px-3.5 py-2.5 text-[0.8125rem] text-[var(--success-text)]">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                <span>{statusMsg}</span>
              </div>
            )}

            {error && (
              <div className="flex items-center gap-2 rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] px-3.5 py-2.5 text-[0.8125rem] text-[var(--danger-text)]">
                <XCircle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {testResult && (
              <div
                className={`rounded-lg border px-3.5 py-2.5 text-[0.8125rem] ${
                  testResult.ok ?? testResult.success
                    ? 'border-[var(--success-border)] bg-[var(--success-bg)] text-[var(--success-text)]'
                    : 'border-[var(--danger-border)] bg-[var(--danger-bg)] text-[var(--danger-text)]'
                }`}
              >
                <div className="flex items-center justify-between font-semibold">
                  <span>
                    {(testResult.ok ?? testResult.success)
                      ? 'Подключение успешно'
                      : 'Проверка не прошла'}
                  </span>
                  {typeof testResult.latency_ms === 'number' && (
                    <span className="font-mono tabular-nums">{testResult.latency_ms} ms</span>
                  )}
                </div>
                {(testResult.message || testResult.reply || testResult.error) && (
                  <div className="mt-1 font-mono">
                    {testResult.message || testResult.reply || testResult.error}
                  </div>
                )}
              </div>
            )}
          </div>

          <hr className="border-[var(--border-subtle)]" />

          {/* Step-by-step Guides (no nested bordered boxes) */}
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
            <div className="space-y-2.5">
              <h2 className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                Как получить бесплатный ключ Google AI Studio
              </h2>
              <ol className="space-y-1.5 pl-5 text-[0.8125rem] leading-relaxed text-[var(--text-secondary)] list-decimal marker:text-[var(--text-muted)]">
                <li>
                  Откройте{' '}
                  <a
                    href="https://aistudio.google.com/apikey"
                    target="_blank"
                    rel="noreferrer"
                    className="font-mono text-[var(--accent)] underline underline-offset-2"
                  >
                    aistudio.google.com/apikey
                  </a>{' '}
                  и войдите в Google-аккаунт.
                </li>
                <li>
                  Нажмите <strong className="text-[var(--text-primary)]">Create API Key</strong> (бесплатный тариф для обучения работает без привязки карты).
                </li>
                <li>
                  Вставьте ключ выше, укажите модель <code className="font-mono">gemini-2.5-flash</code> и проверьте подключение.
                </li>
              </ol>
            </div>

            <div className="space-y-2.5">
              <h2 className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                Как запустить локальный GGUF (Qwen4-35B-A3B-GGUF)
              </h2>
              <div className="space-y-2 text-[0.8125rem] leading-relaxed text-[var(--text-secondary)]">
                <p>
                  <strong className="text-[var(--text-primary)]">Через llama.cpp:</strong> поднимите OpenAI-совместимый сервер на порту <code className="font-mono">8080</code>:
                </p>
                <pre className="overflow-x-auto rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] p-2.5 font-mono text-[0.8125rem] text-[var(--text-primary)]">
                  llama-server -hf Qwen/Qwen4-35B-A3B-GGUF -c 16384 --port 8080
                </pre>
                <p>
                  <strong className="text-[var(--text-primary)]">Через Ollama:</strong> укажите Base URL <code className="font-mono">http://localhost:11434/v1</code> и запустите <code className="font-mono">ollama run qwen4:35b-a3b</code>.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </ModalDialog>
  );
};
