import React, { useState } from 'react';
import { Lock, Loader2, ShieldAlert } from 'lucide-react';
import { api } from '../api/client';
import type { AuthStatusResponse } from '../types/api';

interface AuthLockScreenProps {
  status: AuthStatusResponse;
  onAuthenticated: () => void;
}

export const AuthLockScreen: React.FC<AuthLockScreenProps> = ({
  status,
  onAuthenticated,
}) => {
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!password.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.login(password);
      setPassword('');
      onAuthenticated();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка входа');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] flex items-center justify-center px-4 py-12">
      <main className="w-full max-w-md rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-7 space-y-6">
        <div className="space-y-2">
          <div className="flex items-center gap-2 text-[var(--accent)]">
            {status.production_misconfigured ? (
              <ShieldAlert className="h-5 w-5 text-[var(--danger-text)]" />
            ) : (
              <Lock className="h-5 w-5" />
            )}
            <span className="text-[0.8125rem] font-medium text-[var(--text-muted)]">
              AI Engineer Forge · Защищённый доступ
            </span>
          </div>
          <h1 className="text-[1.625rem] font-semibold tracking-[-0.025em] leading-tight text-[var(--text-primary)]">
            {status.production_misconfigured
              ? 'Требуется настройка мастер-пароля'
              : 'Вход в рабочую студию'}
          </h1>
          <p className="text-[0.9375rem] leading-relaxed text-[var(--text-secondary)]">
            {status.production_misconfigured
              ? 'Сервер запущен в режиме production без переменной FORGE_OWNER_PASSWORD (минимум 12 символов). Задайте секрет в настройках хостинга.'
              : 'Среда выполнения Python/SQL защищена по схеме Zero-Trust (HttpOnly сессия, CSRF и журнал Chain-of-Custody).'}
          </p>
        </div>

        {status.production_misconfigured && status.message && (
          <div className="rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] p-3.5 text-[0.8125rem] font-mono text-[var(--danger-text)]">
            {status.message}
          </div>
        )}

        {!status.production_misconfigured && (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="owner-password"
                className="block text-[0.8125rem] font-medium text-[var(--text-primary)] mb-1.5"
              >
                Мастер-пароль владельца
              </label>
              <input
                id="owner-password"
                type="password"
                autoComplete="current-password"
                autoFocus
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Введите пароль доступа..."
                className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2.5 text-[0.9375rem] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
              />
            </div>

            {error && (
              <div className="rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] px-3.5 py-2.5 text-[0.8125rem] text-[var(--danger-text)]">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting || !password.trim()}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-[var(--accent-fill)] px-4 py-2.5 text-[0.9375rem] font-semibold text-[var(--accent-on-fill)] transition-colors duration-150 hover:bg-[var(--accent-fill-hover)] disabled:opacity-55 cursor-pointer"
            >
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Lock className="h-4 w-4" />
              )}
              <span>Открыть студию</span>
            </button>
          </form>
        )}
      </main>
    </div>
  );
};
