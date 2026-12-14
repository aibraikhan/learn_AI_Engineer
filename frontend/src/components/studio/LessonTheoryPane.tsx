import React from 'react';
import {
  CheckCircle2,
  Database,
  ExternalLink,
  Eye,
  Loader2,
  Save,
} from 'lucide-react';
import type { LessonDetail } from '../../types/api';
import { MarkdownView } from '../MarkdownView';

export type LeftTab = 'lesson' | 'notebook' | 'interview';

interface LessonTheoryPaneProps {
  lesson: LessonDetail;
  leftTab: LeftTab;
  onChangeTab: (tab: LeftTab) => void;
  notebookPage: string;
  notebookSummary: string;
  savingNotebook: boolean;
  notebookMsg: string | null;
  onNotebookPageChange: (value: string) => void;
  onNotebookSummaryChange: (value: string) => void;
  onSaveNotebook: (e: React.FormEvent) => void;
  interviewRevealed: boolean;
  onRevealInterview: () => void;
}

export const LessonTheoryPane: React.FC<LessonTheoryPaneProps> = ({
  lesson,
  leftTab,
  onChangeTab,
  notebookPage,
  notebookSummary,
  savingNotebook,
  notebookMsg,
  onNotebookPageChange,
  onNotebookSummaryChange,
  onSaveNotebook,
  interviewRevealed,
  onRevealInterview,
}) => {
  return (
    <div className="flex w-full lg:w-[44%] flex-col border-b lg:border-b-0 lg:border-r border-[var(--border-subtle)] bg-[var(--bg-surface)] min-h-0 lg:overflow-hidden">
      {/* Underline Tabs */}
      <div className="flex shrink-0 items-center gap-5 border-b border-[var(--border-subtle)] px-5">
        <button
          type="button"
          onClick={() => onChangeTab('lesson')}
          className={`border-b-2 py-2.5 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer ${
            leftTab === 'lesson'
              ? 'border-[var(--accent)] text-[var(--text-primary)]'
              : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]'
          }`}
        >
          Урок 20/80
        </button>
        <button
          type="button"
          onClick={() => onChangeTab('notebook')}
          className={`inline-flex items-center gap-1.5 border-b-2 py-2.5 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer ${
            leftTab === 'notebook'
              ? 'border-[var(--accent)] text-[var(--text-primary)]'
              : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]'
          }`}
        >
          <span>В тетрадь</span>
          {lesson.notebook_entry?.completed && (
            <CheckCircle2 className="h-3.5 w-3.5 text-[var(--success-text)]" />
          )}
        </button>
        <button
          type="button"
          onClick={() => onChangeTab('interview')}
          className={`border-b-2 py-2.5 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer ${
            leftTab === 'interview'
              ? 'border-[var(--accent)] text-[var(--text-primary)]'
              : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]'
          }`}
        >
          Собеседование
        </button>
      </div>

      {/* Left Body (Whitespace & Hairline separated, zero nested boxes) */}
      <div className="flex-1 min-h-0 overflow-y-auto px-6 py-5 space-y-6">
        {leftTab === 'lesson' && (
          <>
            <section>
              <h2 className="mb-2 text-[1.125rem] font-semibold tracking-[-0.015em] text-[var(--text-primary)]">
                Теория (правило 20/80)
              </h2>
              <MarkdownView content={lesson.theory_markdown} />
            </section>

            {lesson.worked_example_markdown && lesson.worked_example_markdown.trim() !== '' && (
              <>
                <hr className="border-[var(--border-subtle)]" />
                <section>
                  <h2 className="mb-2 text-[1.125rem] font-semibold tracking-[-0.015em] text-[var(--text-primary)]">
                    Разобранный пример (вход → шаги → вывод)
                  </h2>
                  <MarkdownView content={lesson.worked_example_markdown} />
                </section>
              </>
            )}

            {lesson.official_docs && (
              <>
                <hr className="border-[var(--border-subtle)]" />
                <section className="space-y-2.5 max-w-[65ch]">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h2 className="text-[1.125rem] font-semibold tracking-[-0.015em] text-[var(--text-primary)]">
                      Официальная документация
                    </h2>
                    {lesson.official_docs.url && (
                      <a
                        href={lesson.official_docs.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[0.8125rem] text-[var(--accent)] hover:underline"
                      >
                        <span>{lesson.official_docs.title || 'Открыть документацию'}</span>
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                  </div>
                  {lesson.official_docs.signature && (
                    <pre className="overflow-x-auto rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] p-3 font-mono text-[0.8125rem] text-[var(--text-primary)]">
                      {lesson.official_docs.signature}
                    </pre>
                  )}
                  <p className="text-[0.9375rem] leading-relaxed text-[var(--text-secondary)]">
                    {lesson.official_docs.ru_explanation}
                  </p>
                </section>
              </>
            )}

            <hr className="border-[var(--border-subtle)]" />

            <section>
              <div className="mb-2 flex items-center justify-between gap-2 max-w-[65ch]">
                <h2 className="text-[1.125rem] font-semibold tracking-[-0.015em] text-[var(--text-primary)]">
                  Практическое задание
                </h2>
                <span className="text-[0.8125rem] text-[var(--text-muted)] tabular-nums">
                  Попыток: {lesson.attempts}
                </span>
              </div>
              <MarkdownView content={lesson.task_markdown} />
            </section>

            {lesson.sql_tables_hint && (
              <>
                <hr className="border-[var(--border-subtle)]" />
                <section className="space-y-2 max-w-[65ch]">
                  <div className="flex items-center gap-1.5 text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                    <Database className="h-4 w-4 text-[var(--accent)]" />
                    <span>Схема таблиц SQLite</span>
                  </div>
                  <pre className="overflow-x-auto rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] p-3 font-mono text-[0.8125rem] leading-relaxed text-[var(--text-primary)] whitespace-pre-wrap">
                    {lesson.sql_tables_hint}
                  </pre>
                </section>
              </>
            )}
          </>
        )}

        {leftTab === 'notebook' && (
          <div className="space-y-6 max-w-[65ch]">
            <div className="border-l-2 border-[var(--warning-text)] bg-[var(--warning-bg)] px-4 py-3.5 rounded-r-lg space-y-2">
              <div className="flex items-center justify-between gap-2 text-[0.8125rem] text-[var(--warning-text)] font-semibold tabular-nums">
                <span className="font-mono">Схема {lesson.notebook_prompt.note_number}</span>
                <span>+15 XP за конспект</span>
              </div>
              <h2 className="text-[1.125rem] font-semibold text-[var(--text-primary)]">
                {lesson.notebook_prompt.title}
              </h2>
              <p className="text-[0.9375rem] leading-relaxed text-[var(--text-primary)]">
                {lesson.notebook_prompt.what_to_draw}
              </p>
              <p className="text-[0.8125rem] text-[var(--text-secondary)]">
                Зачем это знать: {lesson.notebook_prompt.why_it_matters}
              </p>
            </div>

            <form onSubmit={onSaveNotebook} className="space-y-4">
              <div>
                <label
                  htmlFor="notebook-page"
                  className="block text-[0.8125rem] font-medium text-[var(--text-primary)] mb-1.5"
                >
                  Номер страницы в бумажной тетради
                </label>
                <input
                  id="notebook-page"
                  type="text"
                  value={notebookPage}
                  onChange={(e) => onNotebookPageChange(e.target.value)}
                  placeholder="Например: 14"
                  className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-2 font-mono text-[0.9375rem] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
                />
              </div>
              <div>
                <label
                  htmlFor="notebook-summary"
                  className="block text-[0.8125rem] font-medium text-[var(--text-primary)] mb-1.5"
                >
                  Краткий инсайт своими словами (для быстрого поиска)
                </label>
                <textarea
                  id="notebook-summary"
                  rows={4}
                  value={notebookSummary}
                  onChange={(e) => onNotebookSummaryChange(e.target.value)}
                  placeholder="Главное правило или формула, которую важно не забыть..."
                  className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-2 text-[0.9375rem] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
                />
              </div>

              {notebookMsg && (
                <div className="rounded-lg border border-[var(--success-border)] bg-[var(--success-bg)] px-3.5 py-2.5 text-[0.8125rem] text-[var(--success-text)]">
                  {notebookMsg}
                </div>
              )}

              <button
                type="submit"
                disabled={savingNotebook}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-[var(--accent-fill)] px-4 py-2.5 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] transition-colors duration-150 hover:bg-[var(--accent-fill-hover)] disabled:opacity-60 cursor-pointer"
              >
                {savingNotebook ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                <span>
                  {lesson.notebook_entry?.completed
                    ? 'Обновить запись в тетради'
                    : 'Записал в тетрадь (+15 XP)'}
                </span>
              </button>
            </form>
          </div>
        )}

        {leftTab === 'interview' && (
          <div className="space-y-5 max-w-[65ch]">
            <div className="space-y-2">
              <h2 className="text-[1.125rem] font-semibold text-[var(--text-primary)]">
                Вопрос с технического собеседования
              </h2>
              <p className="text-[0.9375rem] leading-relaxed text-[var(--text-primary)]">
                {lesson.interview_trap.question}
              </p>
            </div>

            {!interviewRevealed ? (
              <button
                type="button"
                onClick={onRevealInterview}
                className="inline-flex items-center gap-2 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-4 py-2.5 text-[0.8125rem] font-semibold text-[var(--text-primary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] cursor-pointer"
              >
                <Eye className="h-4 w-4 text-[var(--accent)]" />
                <span>Показать эталонный ответ</span>
              </button>
            ) : (
              <div className="border-l-2 border-[var(--success-text)] bg-[var(--success-bg)] px-4 py-3.5 rounded-r-lg space-y-1.5">
                <div className="text-[0.8125rem] font-semibold text-[var(--success-text)]">
                  Как отвечает сильный инженер
                </div>
                <MarkdownView content={lesson.interview_trap.ideal_answer} />
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
