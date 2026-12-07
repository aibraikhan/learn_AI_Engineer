import React, { useState } from 'react';
import {
  CheckCircle2,
  Copy,
  FolderGit2,
  Loader2,
  Play,
  XCircle,
} from 'lucide-react';
import { api } from '../api/client';
import type { BossBlueprint, BossVerifyResponse, RoadmapModule } from '../types/api';
import { MarkdownView } from './MarkdownView';
import { ModalDialog } from './ModalDialog';

interface BossArenaModalProps {
  module: RoadmapModule;
  boss: BossBlueprint;
  onClose: () => void;
  onVerified: () => void;
}

export const BossArenaModal: React.FC<BossArenaModalProps> = ({
  module,
  boss,
  onClose,
  onVerified,
}) => {
  const [verifying, setVerifying] = useState(false);
  const [result, setResult] = useState<BossVerifyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const handleCopyPath = async () => {
    try {
      await navigator.clipboard.writeText(boss.workspace_dir);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard errors
    }
  };

  const handleVerify = async () => {
    setVerifying(true);
    setError(null);
    try {
      const res = await api.verifyBoss(boss.id);
      setResult(res);
      if (res.passed) {
        onVerified();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка проверки проекта');
    } finally {
      setVerifying(false);
    }
  };

  const isDone = boss.completed || result?.passed;

  return (
    <ModalDialog
      title={`${module.code}: ${boss.title}`}
      subtitle={`Проект модуля · Награда +${boss.xp_reward} XP${isDone ? ' · Пройден' : ''}`}
      onClose={onClose}
      footer={
        <>
          <span className="text-[0.8125rem] text-[var(--text-muted)]">
            Изолированный прогон pytest против папки проекта
          </span>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] cursor-pointer"
            >
              Закрыть
            </button>
            <button
              type="button"
              disabled={verifying}
              onClick={handleVerify}
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent-fill)] px-4 py-2 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] hover:bg-[var(--accent-fill-hover)] disabled:opacity-60 cursor-pointer"
            >
              {verifying ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Play className="h-4 w-4 fill-current" />
              )}
              <span>Проверить проект</span>
            </button>
          </div>
        </>
      }
    >
      <div className="space-y-6">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[0.8125rem] text-[var(--text-secondary)]">
            <span className="inline-flex items-center gap-1.5 font-medium text-[var(--text-primary)]">
              <FolderGit2 className="h-4 w-4 text-[var(--accent)]" />
              <span>Папка проекта (откройте в своём редакторе):</span>
            </span>
            <button
              type="button"
              onClick={handleCopyPath}
              className="inline-flex items-center gap-1 font-medium text-[var(--accent)] hover:underline cursor-pointer"
            >
              <Copy className="h-3.5 w-3.5" />
              <span>{copied ? 'Скопировано' : 'Копировать путь'}</span>
            </button>
          </div>
          <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] px-3.5 py-2.5 font-mono text-[0.8125rem] text-[var(--text-primary)]">
            {boss.workspace_dir}
          </div>
        </div>

        <hr className="border-[var(--border-subtle)]" />

        <div>
          <h2 className="mb-2 text-[1.125rem] font-semibold text-[var(--text-primary)]">
            Техническое задание
          </h2>
          <MarkdownView content={boss.description_markdown} />
        </div>

        {boss.deliverables && boss.deliverables.length > 0 && (
          <>
            <hr className="border-[var(--border-subtle)]" />
            <div>
              <h2 className="mb-2 text-[1.125rem] font-semibold text-[var(--text-primary)]">
                Файлы для сдачи
              </h2>
              <ul className="space-y-1.5 pl-5 list-disc text-[0.9375rem] text-[var(--text-secondary)] marker:text-[var(--text-muted)]">
                {boss.deliverables.map((item, idx) => (
                  <li key={idx} className="font-mono text-[0.8125rem]">
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </>
        )}

        {boss.notebook_blueprint && (
          <div className="border-l-2 border-[var(--warning-text)] bg-[var(--warning-bg)] px-4 py-3 rounded-r-lg space-y-1">
            <div className="text-[0.8125rem] font-semibold text-[var(--warning-text)]">
              Схема в бумажную тетрадь перед началом
            </div>
            <p className="text-[0.9375rem] leading-relaxed text-[var(--text-primary)]">
              {boss.notebook_blueprint}
            </p>
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] p-3 text-[0.8125rem] text-[var(--danger-text)]">
            {error}
          </div>
        )}

        {result && (
          <div className="space-y-3 pt-2 border-t border-[var(--border-subtle)]">
            <div
              className={`flex items-center gap-2 rounded-lg border px-4 py-2.5 text-[0.9375rem] font-semibold ${
                result.passed
                  ? 'border-[var(--success-border)] bg-[var(--success-bg)] text-[var(--success-text)]'
                  : 'border-[var(--danger-border)] bg-[var(--danger-bg)] text-[var(--danger-text)]'
              }`}
            >
              {result.passed ? (
                <>
                  <CheckCircle2 className="h-4 w-4" />
                  <span>
                    Проект принят{result.xp_awarded > 0 ? ` (+${result.xp_awarded} XP)` : ''}
                  </span>
                </>
              ) : (
                <>
                  <XCircle className="h-4 w-4" />
                  <span>Проверка не пройдена — исправьте код и повторите</span>
                </>
              )}
            </div>

            {result.tests && result.tests.length > 0 && (
              <div className="divide-y divide-[var(--border-subtle)] rounded-lg border border-[var(--border-subtle)]">
                {result.tests.map((t, i) => (
                  <div key={i} className="flex items-start gap-2.5 px-3.5 py-2 text-[0.8125rem]">
                    {t.passed ? (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[var(--success-text)]" />
                    ) : (
                      <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--danger-text)]" />
                    )}
                    <div>
                      <div className="font-mono text-[var(--text-primary)]">{t.name}</div>
                      {t.message && (
                        <div className="mt-0.5 font-mono text-[var(--danger-text)]">
                          {t.message}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {(result.stdout || result.stderr) && (
              <pre className="max-h-48 overflow-auto rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] p-3 font-mono text-[0.8125rem] text-[var(--text-primary)]">
                {[result.stdout, result.stderr].filter(Boolean).join('\n')}
              </pre>
            )}
          </div>
        )}
      </div>
    </ModalDialog>
  );
};
