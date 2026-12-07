import React, { useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  Download,
  Loader2,
  LogOut,
  ShieldAlert,
  ShieldCheck,
  Upload,
} from 'lucide-react';
import { api } from '../api/client';
import type { SecurityAuditResponse, UserProfile } from '../types/api';
import { ModalDialog } from './ModalDialog';

interface SecurityModalProps {
  onClose: () => void;
  onBackupImported: (profile?: UserProfile) => void;
  onLoggedOut: () => void;
}

export const SecurityModal: React.FC<SecurityModalProps> = ({
  onClose,
  onBackupImported,
  onLoggedOut,
}) => {
  const [audit, setAudit] = useState<SecurityAuditResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [importing, setImporting] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadAudit = () => {
    setLoading(true);
    setError(null);
    api
      .getSecurityAudit()
      .then((res) => setAudit(res))
      .catch((err) =>
        setError(err instanceof Error ? err.message : 'Не удалось загрузить журнал безопасности'),
      )
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAudit();
  }, []);

  const handleExport = async () => {
    setExporting(true);
    setError(null);
    setStatusMsg(null);
    try {
      const envelope = await api.exportBackup();
      const blob = new Blob([JSON.stringify(envelope, null, 2)], {
        type: 'application/json',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `forge-backup-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setStatusMsg('Подписанный бэкап прогресса сохранён (без API-ключей).');
      loadAudit();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка экспорта бэкапа');
    } finally {
      setExporting(false);
    }
  };

  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    setImporting(true);
    setError(null);
    setStatusMsg(null);
    try {
      const raw = await file.text();
      const parsed = JSON.parse(raw);
      const res = await api.importBackup(parsed);
      setStatusMsg(
        `Прогресс восстановлен (уроков: ${res.lessons_restored}, заметок: ${res.notebooks_restored}, боссов: ${res.bosses_restored}).`,
      );
      onBackupImported(res.profile);
      loadAudit();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Файл бэкапа повреждён или не прошёл проверку HMAC-подписи.',
      );
    } finally {
      setImporting(false);
    }
  };

  const handleLogout = async () => {
    setLoggingOut(true);
    try {
      await api.logout();
      onClose();
      onLoggedOut();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка выхода из сессии');
    } finally {
      setLoggingOut(false);
    }
  };

  return (
    <ModalDialog
      title="Безопасность и Chain-of-Custody"
      subtitle="Криптографический журнал событий (HMAC-SHA256) и подписанный перенос прогресса"
      maxWidthClass="max-w-4xl"
      onClose={onClose}
      footer={
        <>
          <div className="text-[0.8125rem] text-[var(--text-muted)]">
            {audit
              ? `Режим: ${audit.production_mode ? 'Production' : 'Local'} · Песочница: ${audit.sandbox_strict ? 'Strict AST' : 'Env Scrubbed'}`
              : 'Проверка статуса...'}
          </div>
          <div className="flex items-center gap-2.5">
            {audit?.auth_required && (
              <button
                type="button"
                disabled={loggingOut}
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--danger-text)] hover:opacity-90 cursor-pointer"
              >
                {loggingOut ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <LogOut className="h-3.5 w-3.5" />
                )}
                <span>Завершить сессию</span>
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] cursor-pointer"
            >
              Закрыть
            </button>
          </div>
        </>
      }
    >
      {loading && !audit ? (
        <div className="flex items-center justify-center py-12 gap-2 text-[0.9375rem] text-[var(--text-muted)]">
          <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
          <span>Проверяю криптографическую цепочку...</span>
        </div>
      ) : (
        <div className="space-y-6">
          {error && (
            <div className="rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] px-3.5 py-2.5 text-[0.8125rem] text-[var(--danger-text)]">
              {error}
            </div>
          )}

          {statusMsg && (
            <div className="flex items-center gap-2 rounded-lg border border-[var(--success-border)] bg-[var(--success-bg)] px-3.5 py-2.5 text-[0.8125rem] text-[var(--success-text)]">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{statusMsg}</span>
            </div>
          )}

          {/* Chain Verification Summary */}
          {audit && (
            <div
              className={`flex flex-wrap items-center justify-between gap-3 rounded-lg border px-4 py-3 ${
                audit.chain_valid
                  ? 'border-[var(--success-border)] bg-[var(--success-bg)] text-[var(--success-text)]'
                  : 'border-[var(--danger-border)] bg-[var(--danger-bg)] text-[var(--danger-text)]'
              }`}
            >
              <div className="flex items-center gap-2.5">
                {audit.chain_valid ? (
                  <ShieldCheck className="h-5 w-5 shrink-0" />
                ) : (
                  <ShieldAlert className="h-5 w-5 shrink-0" />
                )}
                <div>
                  <div className="text-[0.9375rem] font-semibold">
                    {audit.chain_valid
                      ? 'Цепочка Chain-of-Custody цела (HMAC-SHA256 подтверждён)'
                      : `Обнаружено нарушение целостности на записи #${audit.broken_at_seq}`}
                  </div>
                  <div className="text-[0.8125rem] font-mono opacity-90 tabular-nums">
                    Записей: {audit.total_entries} · Head HMAC: {audit.head_hmac.slice(0, 16)}…
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Signed Backup Controls */}
          <div className="flex flex-wrap items-center justify-between gap-4 border-y border-[var(--border-subtle)] py-4">
            <div className="space-y-0.5 max-w-lg">
              <h2 className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                Подписанный бэкап прогресса (SHA-256 + HMAC)
              </h2>
              <p className="text-[0.8125rem] text-[var(--text-secondary)]">
                Позволяет безопасно переносить XP, черновики, тетрадь и FSRS между MacBook и облаком. API-ключи в бэкап не включаются.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                disabled={exporting}
                onClick={handleExport}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] cursor-pointer"
              >
                {exporting ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Download className="h-3.5 w-3.5 text-[var(--accent)]" />
                )}
                <span>Скачать бэкап</span>
              </button>

              <input
                ref={fileInputRef}
                type="file"
                accept="application/json,.json"
                onChange={handleImportFile}
                className="hidden"
              />
              <button
                type="button"
                disabled={importing}
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent-fill)] px-3.5 py-2 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] hover:bg-[var(--accent-fill-hover)] cursor-pointer"
              >
                {importing ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Upload className="h-3.5 w-3.5" />
                )}
                <span>Восстановить</span>
              </button>
            </div>
          </div>

          {/* Audit Events Table */}
          <div className="space-y-2.5">
            <h2 className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
              Последние события в цепочке аудита
            </h2>
            {!audit || audit.recent_events.length === 0 ? (
              <p className="py-6 text-center text-[0.8125rem] text-[var(--text-muted)]">
                Событий пока нет — запустите любой урок или войдите в систему.
              </p>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-[var(--border-subtle)]">
                <table className="w-full text-left text-[0.8125rem]">
                  <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                    <tr>
                      <th scope="col" className="px-3 py-2 font-semibold">#</th>
                      <th scope="col" className="px-3 py-2 font-semibold">Событие</th>
                      <th scope="col" className="px-3 py-2 font-semibold">Объект</th>
                      <th scope="col" className="px-3 py-2 font-semibold">SHA-256 кода</th>
                      <th scope="col" className="px-3 py-2 font-semibold">HMAC</th>
                      <th scope="col" className="px-3 py-2 font-semibold">Время (UTC)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] font-mono">
                    {audit.recent_events.map((ev) => (
                      <tr key={ev.seq} className="hover:bg-[var(--bg-subtle)]">
                        <td className="px-3 py-2 text-[var(--text-muted)] tabular-nums">
                          {ev.seq}
                        </td>
                        <td className="px-3 py-2 font-sans font-medium text-[var(--text-primary)] whitespace-nowrap">
                          {ev.event_type}
                        </td>
                        <td className="px-3 py-2 text-[var(--text-secondary)] whitespace-nowrap">
                          {ev.target_id || '—'}
                        </td>
                        <td className="px-3 py-2 text-[var(--text-muted)] whitespace-nowrap">
                          {ev.payload_sha256.slice(0, 12)}…
                        </td>
                        <td className="px-3 py-2 text-[var(--text-muted)] whitespace-nowrap">
                          {ev.entry_hmac.slice(0, 12)}…
                        </td>
                        <td className="px-3 py-2 text-[var(--text-muted)] whitespace-nowrap tabular-nums">
                          {ev.timestamp.replace('T', ' ').slice(0, 19)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </ModalDialog>
  );
};
