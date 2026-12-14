import React, { useEffect, useRef, useState } from 'react';
import Editor, { type OnMount } from '@monaco-editor/react';
import {
  CheckCircle2,
  Code2,
  Copy,
  FileText,
  FolderGit2,
  Loader2,
  Play,
  Save,
  XCircle,
} from 'lucide-react';
import { api } from '../api/client';
import type { ResolvedColorScheme } from '../hooks/useColorScheme';
import type {
  BossBlueprint,
  BossFileItem,
  BossVerifyResponse,
  RoadmapModule,
} from '../types/api';
import { MarkdownView } from './MarkdownView';
import { ModalDialog } from './ModalDialog';

interface BossArenaModalProps {
  module: RoadmapModule;
  boss: BossBlueprint;
  resolvedScheme?: ResolvedColorScheme;
  onClose: () => void;
  onVerified: () => void;
}

type ModalTab = 'brief' | 'editor';

export const BossArenaModal: React.FC<BossArenaModalProps> = ({
  module,
  boss,
  resolvedScheme = 'light',
  onClose,
  onVerified,
}) => {
  const [tab, setTab] = useState<ModalTab>('brief');
  const [verifying, setVerifying] = useState(false);
  const [result, setResult] = useState<BossVerifyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const [files, setFiles] = useState<BossFileItem[]>([]);
  const [loadingFiles, setLoadingFiles] = useState(false);
  const [activeFile, setActiveFile] = useState<string>('');
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [savedSnapshot, setSavedSnapshot] = useState<Record<string, string>>({});
  const [savingFile, setSavingFile] = useState(false);
  const [saveNotice, setSaveNotice] = useState<string | null>(null);

  const monacoTheme = resolvedScheme === 'dark' ? 'vs-dark' : 'vs';

  const loadFiles = async () => {
    setLoadingFiles(true);
    setError(null);
    try {
      const res = await api.getBossFiles(boss.id);
      setFiles(res.files);
      const map: Record<string, string> = {};
      for (const f of res.files) {
        map[f.filename] = f.content;
      }
      setDrafts(map);
      setSavedSnapshot(map);
      if (res.files.length > 0 && !activeFile) {
        setActiveFile(res.files[0].filename);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось загрузить файлы проекта');
    } finally {
      setLoadingFiles(false);
    }
  };

  useEffect(() => {
    if (tab === 'editor' && files.length === 0 && !loadingFiles) {
      void loadFiles();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab]);

  const dirtyFiles = Object.keys(drafts).filter((name) => drafts[name] !== savedSnapshot[name]);
  const hasDirty = dirtyFiles.length > 0;

  const saveSingleFile = async (filename: string): Promise<boolean> => {
    if (!filename || !(filename in drafts)) return true;
    setSavingFile(true);
    setSaveNotice(null);
    setError(null);
    try {
      await api.saveBossFile(boss.id, filename, drafts[filename]);
      setSavedSnapshot((prev) => ({ ...prev, [filename]: drafts[filename] }));
      setSaveNotice(`Файл ${filename} сохранён`);
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : `Не удалось сохранить ${filename}`);
      return false;
    } finally {
      setSavingFile(false);
    }
  };

  const saveCurrentRef = useRef<() => void>(() => {});
  saveCurrentRef.current = () => {
    if (activeFile) {
      void saveSingleFile(activeFile);
    }
  };

  const handleEditorMount: OnMount = (editor, monaco) => {
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
      saveCurrentRef.current();
    });
  };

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
    setSaveNotice(null);
    try {
      // Flush any unsaved browser edits before running pytest
      for (const fname of dirtyFiles) {
        const ok = await saveSingleFile(fname);
        if (!ok) {
          setVerifying(false);
          return;
        }
      }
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

  const currentFileObj = files.find((f) => f.filename === activeFile);
  const isDone = boss.completed || result?.passed;

  return (
    <ModalDialog
      title={`${module.code}: ${boss.title}`}
      subtitle={`Проект модуля · Награда +${boss.xp_reward} XP${isDone ? ' · Пройден' : ''}`}
      maxWidthClass="max-w-5xl"
      onClose={onClose}
      footer={
        <>
          <span className="text-[0.8125rem] text-[var(--text-muted)]">
            {saveNotice
              ? saveNotice
              : hasDirty
                ? `Несохранённые файлы: ${dirtyFiles.join(', ')}`
                : 'Изолированный прогон pytest против папки проекта'}
          </span>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] cursor-pointer"
            >
              Закрыть
            </button>
            {tab === 'editor' && activeFile && (
              <button
                type="button"
                disabled={savingFile || !hasDirty}
                onClick={() => void saveSingleFile(activeFile)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3.5 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] disabled:opacity-45 cursor-pointer disabled:cursor-not-allowed"
              >
                {savingFile ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                <span>Сохранить (⌘S)</span>
              </button>
            )}
            <button
              type="button"
              disabled={verifying || savingFile}
              onClick={handleVerify}
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent-fill)] px-4 py-2 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] hover:bg-[var(--accent-fill-hover)] disabled:opacity-60 cursor-pointer"
            >
              {verifying ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Play className="h-4 w-4 fill-current" />
              )}
              <span>{hasDirty ? 'Сохранить и проверить' : 'Проверить проект'}</span>
            </button>
          </div>
        </>
      }
    >
      <div className="space-y-5">
        {/* Mode switcher: Brief vs In-Browser Editor */}
        <div
          role="tablist"
          aria-label="Режим работы с проектом"
          className="inline-flex items-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-1 text-[0.8125rem]"
        >
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'brief'}
            onClick={() => setTab('brief')}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors cursor-pointer ${
              tab === 'brief'
                ? 'bg-[var(--bg-surface)] font-semibold text-[var(--text-primary)] shadow-xs'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            }`}
          >
            <FileText className="h-3.5 w-3.5" />
            <span>Задание и схема</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'editor'}
            onClick={() => setTab('editor')}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors cursor-pointer ${
              tab === 'editor'
                ? 'bg-[var(--bg-surface)] font-semibold text-[var(--text-primary)] shadow-xs'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            }`}
          >
            <Code2 className="h-3.5 w-3.5" />
            <span>Редактор файлов ({boss.deliverables.length})</span>
            {hasDirty && <span className="text-[var(--warning-text)]">•</span>}
          </button>
        </div>

        {tab === 'brief' && (
          <>
            <div className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[0.8125rem] text-[var(--text-secondary)]">
                <span className="inline-flex items-center gap-1.5 font-medium text-[var(--text-primary)]">
                  <FolderGit2 className="h-4 w-4 text-[var(--accent)]" />
                  <span>Папка проекта (в IDE или во вкладке «Редактор файлов»):</span>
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
          </>
        )}

        {tab === 'editor' && (
          <div className="space-y-3">
            {loadingFiles ? (
              <div className="flex items-center justify-center gap-2 py-12 text-[0.8125rem] text-[var(--text-muted)]">
                <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
                <span>Загружаю файлы проекта...</span>
              </div>
            ) : (
              <>
                <div className="flex flex-wrap items-center gap-2">
                  {files.map((f) => {
                    const isActive = f.filename === activeFile;
                    const isDirty = drafts[f.filename] !== savedSnapshot[f.filename];
                    return (
                      <button
                        key={f.filename}
                        type="button"
                        onClick={() => setActiveFile(f.filename)}
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 font-mono text-[0.8125rem] transition-colors cursor-pointer ${
                          isActive
                            ? 'border-[var(--accent)] bg-[var(--bg-subtle)] font-semibold text-[var(--text-primary)]'
                            : 'border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                        }`}
                      >
                        <span>{f.filename}</span>
                        {isDirty && <span className="text-[var(--warning-text)]">•</span>}
                      </button>
                    );
                  })}
                </div>

                {currentFileObj && (
                  <div className="h-[360px] overflow-hidden rounded-lg border border-[var(--border-subtle)]">
                    <Editor
                      height="100%"
                      language={currentFileObj.language}
                      value={drafts[currentFileObj.filename] ?? ''}
                      onChange={(val) =>
                        setDrafts((prev) => ({
                          ...prev,
                          [currentFileObj.filename]: val ?? '',
                        }))
                      }
                      onMount={handleEditorMount}
                      theme={monacoTheme}
                      options={{
                        fontSize: 13.5,
                        lineHeight: 21,
                        fontFamily: "'JetBrains Mono', ui-monospace, SFMono-Regular, monospace",
                        minimap: { enabled: false },
                        scrollBeyondLastLine: false,
                        automaticLayout: true,
                        tabSize: 4,
                        insertSpaces: true,
                        inlineSuggest: { enabled: false },
                        padding: { top: 12, bottom: 12 },
                      }}
                    />
                  </div>
                )}
              </>
            )}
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
