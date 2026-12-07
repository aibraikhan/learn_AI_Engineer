import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Editor, { type Monaco, type OnMount } from '@monaco-editor/react';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Award,
  CheckCircle2,
  ChevronLeft,
  Copy,
  Database,
  ExternalLink,
  Eye,
  HelpCircle,
  Loader2,
  Lock,
  Play,
  RotateCcw,
  Save,
  Send,
  Unlock,
  XCircle,
} from 'lucide-react';
import { api } from '../api/client';
import type { ResolvedColorScheme } from '../hooks/useColorScheme';
import type {
  AIMode,
  DifficultyLevel,
  LessonDetail,
  RunResult,
  UserProfile,
} from '../types/api';
import { MarkdownView } from './MarkdownView';

interface PracticeStudioProps {
  lessonId: string;
  aiMode: AIMode;
  resolvedScheme: ResolvedColorScheme;
  onBackToRoadmap: () => void;
  onSelectLesson: (lessonId: string) => void;
  onProfileUpdated: (profile?: UserProfile) => void;
  onOpenAISettings: () => void;
}

type LeftTab = 'lesson' | 'notebook' | 'interview';
type BottomTab = 'output' | 'hints' | 'solution' | 'playground';

const HINT_PENALTIES = [
  { level: 1, pct: 15, label: 'Уровень 1: Направление', desc: 'Подсказка по алгоритму (-15% XP)' },
  { level: 2, pct: 30, label: 'Уровень 2: Структура', desc: 'Сигнатура и ключевые шаги (-30% XP)' },
  { level: 3, pct: 50, label: 'Уровень 3: Почти код', desc: 'Детальный план реализации (-50% XP)' },
];

const DIFFICULTY_LABELS: Record<DifficultyLevel, string> = {
  beginner: 'Базовый',
  intermediate: 'Средний',
  advanced: 'Продвинутый',
};

export const PracticeStudio: React.FC<PracticeStudioProps> = ({
  lessonId,
  aiMode,
  resolvedScheme,
  onBackToRoadmap,
  onSelectLesson,
  onProfileUpdated,
  onOpenAISettings,
}) => {
  const [lesson, setLesson] = useState<LessonDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [code, setCode] = useState('');
  const [hardcoreMode, setHardcoreMode] = useState(false);
  const [draftStatus, setDraftStatus] = useState<'saved' | 'saving' | 'idle'>('idle');

  const [leftTab, setLeftTab] = useState<LeftTab>('lesson');
  const [bottomTab, setBottomTab] = useState<BottomTab>('output');

  const [running, setRunning] = useState(false);
  const [runResult, setRunResult] = useState<RunResult | null>(null);
  const [runError, setRunError] = useState<string | null>(null);

  // Notebook state
  const [notebookPage, setNotebookPage] = useState('');
  const [notebookSummary, setNotebookSummary] = useState('');
  const [savingNotebook, setSavingNotebook] = useState(false);
  const [notebookMsg, setNotebookMsg] = useState<string | null>(null);

  // Interview tab state
  const [interviewRevealed, setInterviewRevealed] = useState(false);

  // Hints / Solution state
  const [unlockingHint, setUnlockingHint] = useState<number | null>(null);
  const [unlockingSolution, setUnlockingSolution] = useState(false);
  const [resettingCleanSlate, setResettingCleanSlate] = useState(false);
  const [copiedSolution, setCopiedSolution] = useState(false);

  // AI Playground state (M8-M10)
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

  const codeRef = useRef(code);
  codeRef.current = code;

  const lessonRef = useRef(lesson);
  lessonRef.current = lesson;

  const monacoRef = useRef<Monaco | null>(null);
  const draftTimerRef = useRef<number | null>(null);
  const skipNextDraftRef = useRef(false);

  const monacoThemeName = resolvedScheme === 'dark' ? 'forge-calm-dark' : 'forge-calm-light';

  const isAiPlaygroundModule = useMemo(() => {
    if (!lesson) return false;
    if (lesson.ai_setup_required !== undefined && lesson.ai_setup_required !== null) {
      return Boolean(lesson.ai_setup_required && lesson.ai_setup_required !== 'none');
    }
    return ['M8', 'M9', 'M10'].includes(lesson.module_code.toUpperCase());
  }, [lesson]);

  // Keep Monaco synced with light/dark theme switches
  useEffect(() => {
    if (monacoRef.current) {
      monacoRef.current.editor.setTheme(monacoThemeName);
    }
  }, [monacoThemeName]);

  // Load lesson
  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    setRunResult(null);
    setRunError(null);
    setNotebookMsg(null);
    setInterviewRevealed(false);
    setLeftTab('lesson');
    setBottomTab('output');
    setPgOutput(null);
    setPgError(null);

    api
      .getLesson(lessonId)
      .then((data) => {
        if (!active) return;
        setLesson(data);
        skipNextDraftRef.current = true;
        setCode(data.saved_code ?? data.starter_code ?? '');
        setNotebookPage(data.notebook_entry?.notebook_page ?? '');
        setNotebookSummary(data.notebook_entry?.personal_summary ?? '');
        setDraftStatus('idle');
      })
      .catch((err) => {
        if (!active) return;
        setLoadError(err instanceof Error ? err.message : 'Не удалось загрузить урок');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
      if (draftTimerRef.current) {
        window.clearTimeout(draftTimerRef.current);
      }
    };
  }, [lessonId]);

  // Auto-save draft
  useEffect(() => {
    if (!lesson) return;
    if (skipNextDraftRef.current) {
      skipNextDraftRef.current = false;
      return;
    }

    if (draftTimerRef.current) {
      window.clearTimeout(draftTimerRef.current);
    }

    setDraftStatus('saving');
    draftTimerRef.current = window.setTimeout(() => {
      api
        .saveDraft(lesson.id, code)
        .then(() => setDraftStatus('saved'))
        .catch(() => setDraftStatus('idle'));
    }, 750);

    return () => {
      if (draftTimerRef.current) {
        window.clearTimeout(draftTimerRef.current);
      }
    };
  }, [code, lesson]);

  const handleRun = useCallback(async () => {
    const curLesson = lessonRef.current;
    if (!curLesson || running) return;
    setRunning(true);
    setRunError(null);
    setBottomTab('output');

    try {
      const res = await api.runLesson(curLesson.id, codeRef.current);
      setRunResult(res);
      setLesson((prev) =>
        prev
          ? {
              ...prev,
              attempts: prev.attempts + 1,
              status: res.passed ? 'passed' : prev.status === 'passed' ? 'passed' : 'in_progress',
              can_unlock_solution: res.can_unlock_solution || prev.can_unlock_solution,
              clean_slate_required: res.clean_slate_cleared ? false : prev.clean_slate_required,
            }
          : prev,
      );
      onProfileUpdated(res.profile);
    } catch (err) {
      setRunError(err instanceof Error ? err.message : 'Ошибка выполнения кода');
    } finally {
      setRunning(false);
    }
  }, [running, onProfileUpdated]);

  const handleRunRef = useRef(handleRun);
  handleRunRef.current = handleRun;

  const handleEditorMount: OnMount = (editor, monaco) => {
    monacoRef.current = monaco;

    monaco.editor.defineTheme('forge-calm-light', {
      base: 'vs',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '666b75', fontStyle: 'italic' },
        { token: 'keyword', foreground: '1f496b' },
        { token: 'string', foreground: '166534' },
        { token: 'number', foreground: '9a3412' },
        { token: 'type', foreground: '5b21b6' },
      ],
      colors: {
        'editor.background': '#fafaf8',
        'editor.foreground': '#18191c',
        'editorLineNumber.foreground': '#8c919a',
        'editorLineNumber.activeForeground': '#18191c',
        'editor.lineHighlightBackground': '#f0f0ea',
        'editor.selectionBackground': '#d5e3ee',
        'editorCursor.foreground': '#1f496b',
      },
    });

    monaco.editor.defineTheme('forge-calm-dark', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '88909f', fontStyle: 'italic' },
        { token: 'keyword', foreground: '7aa2f7' },
        { token: 'string', foreground: '86efac' },
        { token: 'number', foreground: 'f3c969' },
        { token: 'type', foreground: 'c4b5fd' },
      ],
      colors: {
        'editor.background': '#191b1f',
        'editor.foreground': '#e5e7eb',
        'editorLineNumber.foreground': '#5c6370',
        'editorLineNumber.activeForeground': '#e5e7eb',
        'editor.lineHighlightBackground': '#20242c',
        'editor.selectionBackground': '#2d3f5e',
        'editorCursor.foreground': '#7aa2f7',
      },
    });

    monaco.editor.setTheme(monacoThemeName);

    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => {
      handleRunRef.current();
    });
  };

  const handleResetDraft = async () => {
    if (!lesson) return;
    const starter = lesson.starter_code ?? '';
    setCode(starter);
    setDraftStatus('saving');
    try {
      await api.saveDraft(lesson.id, starter);
      setDraftStatus('saved');
    } catch {
      setDraftStatus('idle');
    }
  };

  const handleResetCleanSlate = async () => {
    if (!lesson || resettingCleanSlate) return;
    setResettingCleanSlate(true);
    try {
      await api.resetCleanSlate(lesson.id);
      const starter = lesson.starter_code ?? '';
      skipNextDraftRef.current = true;
      setCode(starter);
      await api.saveDraft(lesson.id, starter);
      setLesson((prev) => (prev ? { ...prev, clean_slate_required: false } : prev));
    } catch (err) {
      setRunError(err instanceof Error ? err.message : 'Ошибка сброса Clean Slate');
    } finally {
      setResettingCleanSlate(false);
    }
  };

  const handleUnlockHint = async (level: number) => {
    if (!lesson || unlockingHint !== null) return;
    setUnlockingHint(level);
    try {
      const res = await api.unlockHint(lesson.id, level);
      setLesson((prev) =>
        prev
          ? {
              ...prev,
              unlocked_hints: res.unlocked_hints,
              unlocked_hint_levels: res.unlocked_hints.map((h) => h.level),
              max_xp_multiplier: res.max_xp_multiplier,
            }
          : prev,
      );
    } catch (err) {
      setRunError(err instanceof Error ? err.message : 'Не удалось открыть подсказку');
    } finally {
      setUnlockingHint(null);
    }
  };

  const handleUnlockSolution = async () => {
    if (!lesson || unlockingSolution) return;
    setUnlockingSolution(true);
    try {
      const res = await api.unlockSolution(lesson.id);
      setLesson((prev) =>
        prev
          ? {
              ...prev,
              solution_unlocked: true,
              reference_solution: res.reference_solution,
              clean_slate_required: res.clean_slate_required,
              max_xp_multiplier: prev.status === 'passed' ? prev.max_xp_multiplier : 1.0,
            }
          : prev,
      );
    } catch (err) {
      setRunError(err instanceof Error ? err.message : 'Не удалось открыть эталон');
    } finally {
      setUnlockingSolution(false);
    }
  };

  const handleSaveNotebook = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!lesson || savingNotebook) return;
    setSavingNotebook(true);
    setNotebookMsg(null);
    try {
      const res = await api.saveNotebook(lesson.id, {
        completed: true,
        notebook_page: notebookPage.trim(),
        personal_summary: notebookSummary.trim(),
      });
      setLesson((prev) =>
        prev ? { ...prev, notebook_entry: res.notebook_entry } : prev,
      );
      setNotebookMsg(
        res.xp_awarded > 0
          ? `Записано в тетрадь. Начислено +${res.xp_awarded} XP.`
          : 'Запись в тетради обновлена.',
      );
      onProfileUpdated(res.profile);
    } catch (err) {
      setNotebookMsg(err instanceof Error ? err.message : 'Ошибка сохранения в тетрадь');
    } finally {
      setSavingNotebook(false);
    }
  };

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

  if (loading) {
    return (
      <div className="flex h-[calc(100vh-58px)] items-center justify-center gap-2.5 text-[0.9375rem] text-[var(--text-muted)]">
        <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
        <span>Загружаю Practice Studio...</span>
      </div>
    );
  }

  if (loadError || !lesson) {
    return (
      <div className="mx-auto max-w-xl p-8 text-center space-y-4">
        <div className="rounded-xl border border-[var(--danger-border)] bg-[var(--danger-bg)] p-5 text-[0.9375rem] text-[var(--danger-text)]">
          {loadError || 'Урок не найден'}
        </div>
        <button
          type="button"
          onClick={onBackToRoadmap}
          className="inline-flex items-center gap-2 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-4 py-2 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] cursor-pointer"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>К программе</span>
        </button>
      </div>
    );
  }

  const isPureBrainEligible =
    lesson.unlocked_hints.length === 0 && !lesson.solution_unlocked;

  return (
    <div className="flex flex-1 min-h-0 flex-col bg-[var(--bg-canvas)] lg:flex-none lg:h-[calc(100vh-58px)] lg:overflow-hidden">
      {/* Studio Sub-header */}
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 sm:px-6 py-2.5">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={onBackToRoadmap}
            className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[0.8125rem] font-medium text-[var(--text-secondary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] cursor-pointer shrink-0"
          >
            <ChevronLeft className="h-4 w-4" />
            <span>Программа</span>
          </button>

          <span className="font-mono text-[0.8125rem] font-semibold text-[var(--text-muted)] tabular-nums shrink-0">
            {lesson.module_code}-{String(lesson.order).padStart(2, '0')}
          </span>

          <h1 className="truncate text-[1.125rem] font-semibold tracking-[-0.015em] text-[var(--text-primary)]">
            {lesson.title}
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-[0.8125rem] text-[var(--text-secondary)] tabular-nums">
          {lesson.difficulty && DIFFICULTY_LABELS[lesson.difficulty] && (
            <span className="text-[var(--text-muted)]">
              {DIFFICULTY_LABELS[lesson.difficulty]}
            </span>
          )}
          <span>
            {isPureBrainEligible
              ? `Pure Brain x${lesson.max_xp_multiplier.toFixed(1)}`
              : `Множитель x${lesson.max_xp_multiplier.toFixed(2)}`}
          </span>
          <span className="font-mono text-[var(--text-primary)] font-medium">
            +{lesson.xp} XP
          </span>

          {lesson.status === 'passed' && (
            <span className="inline-flex items-center gap-1 font-medium text-[var(--success-text)]">
              <CheckCircle2 className="h-4 w-4" />
              <span>Сдано</span>
            </span>
          )}

          <div className="flex items-center gap-1 pl-1 border-l border-[var(--border-subtle)]">
            <button
              type="button"
              disabled={!lesson.prev_lesson_id}
              onClick={() => lesson.prev_lesson_id && onSelectLesson(lesson.prev_lesson_id)}
              title="Предыдущий урок"
              aria-label="Предыдущий урок"
              className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] disabled:opacity-35 cursor-pointer disabled:cursor-not-allowed"
            >
              <ArrowLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              disabled={!lesson.next_lesson_id}
              onClick={() => lesson.next_lesson_id && onSelectLesson(lesson.next_lesson_id)}
              title="Следующий урок"
              aria-label="Следующий урок"
              className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] disabled:opacity-35 cursor-pointer disabled:cursor-not-allowed"
            >
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* 3-Pane Split Layout */}
      <div className="flex flex-1 min-h-0 flex-col lg:flex-row lg:overflow-hidden">
        {/* LEFT PANE: Theory, Official Docs, Notebook, Interview */}
        <div className="flex w-full lg:w-[44%] flex-col border-b lg:border-b-0 lg:border-r border-[var(--border-subtle)] bg-[var(--bg-surface)] min-h-0 lg:overflow-hidden">
          {/* Underline Tabs */}
          <div className="flex shrink-0 items-center gap-5 border-b border-[var(--border-subtle)] px-5">
            <button
              type="button"
              onClick={() => setLeftTab('lesson')}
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
              onClick={() => setLeftTab('notebook')}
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
              onClick={() => setLeftTab('interview')}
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

                <form onSubmit={handleSaveNotebook} className="space-y-4">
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
                      onChange={(e) => setNotebookPage(e.target.value)}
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
                      onChange={(e) => setNotebookSummary(e.target.value)}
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
                    onClick={() => setInterviewRevealed(true)}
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

        {/* RIGHT PANE: Top (Monaco Editor) + Bottom (Tests, Hints, Solution, AI Playground) */}
        <div className="flex flex-1 flex-col min-h-0 min-w-0 bg-[var(--bg-surface)] lg:overflow-hidden">
          {/* Clean Slate Banner */}
          {lesson.clean_slate_required && (
            <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[var(--warning-border)] bg-[var(--warning-bg)] px-4 py-2 text-[0.8125rem]">
              <div className="flex items-center gap-2 text-[var(--warning-text)]">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                <span>
                  Вы открывали эталон. Для зачёта сбросьте редактор (Clean Slate) и напишите решение по памяти.
                </span>
              </div>
              <button
                type="button"
                disabled={resettingCleanSlate}
                onClick={handleResetCleanSlate}
                className="inline-flex items-center gap-1.5 rounded-md border border-[var(--warning-border)] bg-[var(--bg-surface)] px-2.5 py-1 font-semibold text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] cursor-pointer"
              >
                {resettingCleanSlate ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <RotateCcw className="h-3.5 w-3.5" />
                )}
                <span>Сбросить Clean Slate</span>
              </button>
            </div>
          )}

          {/* Editor Toolbar */}
          <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] bg-[var(--bg-subtle)] px-4 py-2">
            <div className="flex items-center gap-3 text-[0.8125rem]">
              <span className="font-mono font-medium text-[var(--text-primary)]">
                {lesson.lesson_type === 'sql' ? 'query.sql' : 'solution.py'}
              </span>
              <span className="text-[var(--text-muted)]">
                {draftStatus === 'saving'
                  ? 'Сохраняю...'
                  : draftStatus === 'saved'
                    ? 'Черновик сохранён'
                    : 'AI-автодополнение отключено'}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              {/* Native Checkbox Switch for Hardcore Mode (non-button control) */}
              <label
                title="Отключает даже базовые подсказки синтаксиса как на живом интервью"
                className="inline-flex items-center gap-2 text-[0.8125rem] text-[var(--text-secondary)] cursor-pointer select-none"
              >
                <input
                  type="checkbox"
                  checked={hardcoreMode}
                  onChange={(e) => setHardcoreMode(e.target.checked)}
                  className="h-4 w-4 rounded cursor-pointer"
                />
                <span>Режим собеседования</span>
              </label>

              <button
                type="button"
                onClick={handleResetDraft}
                title="Сбросить код к стартовому шаблону"
                className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[0.8125rem] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>Сброс</span>
              </button>

              <button
                type="button"
                disabled={running}
                onClick={handleRun}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent-fill)] px-3.5 py-1.5 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] transition-colors duration-150 hover:bg-[var(--accent-fill-hover)] disabled:opacity-60 cursor-pointer"
              >
                {running ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Play className="h-3.5 w-3.5 fill-current" />
                )}
                <span>Запустить (⌘↵)</span>
              </button>
            </div>
          </div>

          {/* RIGHT TOP: Monaco Editor */}
          <div className="h-[300px] lg:h-[46%] lg:shrink-0 min-h-[220px] border-b border-[var(--border-subtle)]">
            <Editor
              height="100%"
              language={lesson.lesson_type === 'sql' ? 'sql' : 'python'}
              value={code}
              onChange={(val) => setCode(val ?? '')}
              onMount={handleEditorMount}
              theme={monacoThemeName}
              options={{
                fontSize: 14,
                lineHeight: 22,
                fontFamily: "'JetBrains Mono', ui-monospace, SFMono-Regular, monospace",
                minimap: { enabled: false },
                scrollBeyondLastLine: false,
                automaticLayout: true,
                tabSize: 4,
                insertSpaces: true,
                padding: { top: 14, bottom: 14 },
                inlineSuggest: { enabled: false },
                quickSuggestions: hardcoreMode ? false : { other: true, comments: false, strings: false },
                suggestOnTriggerCharacters: !hardcoreMode,
                parameterHints: { enabled: !hardcoreMode },
                wordBasedSuggestions: hardcoreMode ? 'off' : 'currentDocument',
                acceptSuggestionOnEnter: hardcoreMode ? 'off' : 'on',
                snippetSuggestions: hardcoreMode ? 'none' : 'inline',
              }}
            />
          </div>

          {/* RIGHT BOTTOM: Tests/Output, Hints, Solution, AI Playground */}
          <div className="flex flex-1 min-h-[200px] lg:min-h-0 flex-col bg-[var(--bg-surface)] lg:overflow-hidden">
            {/* Underline Tabs */}
            <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] px-4">
              <div className="flex items-center gap-5">
                <button
                  type="button"
                  onClick={() => setBottomTab('output')}
                  className={`border-b-2 py-2.5 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer ${
                    bottomTab === 'output'
                      ? 'border-[var(--accent)] text-[var(--text-primary)]'
                      : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  Тесты и вывод
                </button>

                <button
                  type="button"
                  onClick={() => setBottomTab('hints')}
                  className={`border-b-2 py-2.5 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer tabular-nums ${
                    bottomTab === 'hints'
                      ? 'border-[var(--accent)] text-[var(--text-primary)]'
                      : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  Подсказки ({lesson.unlocked_hints.length}/{lesson.total_hints || 3})
                </button>

                <button
                  type="button"
                  onClick={() => setBottomTab('solution')}
                  className={`inline-flex items-center gap-1.5 border-b-2 py-2.5 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer ${
                    bottomTab === 'solution'
                      ? 'border-[var(--accent)] text-[var(--text-primary)]'
                      : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  {lesson.solution_unlocked ? (
                    <Unlock className="h-3.5 w-3.5 text-[var(--success-text)]" />
                  ) : (
                    <Lock className="h-3.5 w-3.5" />
                  )}
                  <span>Эталон</span>
                </button>

                {isAiPlaygroundModule && (
                  <button
                    type="button"
                    onClick={() => setBottomTab('playground')}
                    className={`border-b-2 py-2.5 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer ${
                      bottomTab === 'playground'
                        ? 'border-[var(--accent)] text-[var(--text-primary)]'
                        : 'border-transparent text-[var(--accent)] hover:opacity-80'
                    }`}
                  >
                    AI Playground
                  </button>
                )}
              </div>

              {runResult && (
                <div className="font-mono text-[0.8125rem] text-[var(--text-muted)] tabular-nums">
                  {runResult.execution_ms} ms
                </div>
              )}
            </div>

            {/* Bottom Content */}
            <div className="flex-1 min-h-0 overflow-y-auto p-4 sm:p-5">
              {/* TAB: Output / Tests */}
              {bottomTab === 'output' && (
                <div className="space-y-4">
                  {runError && (
                    <div className="rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] p-3 text-[0.8125rem] text-[var(--danger-text)]">
                      {runError}
                    </div>
                  )}

                  {!runResult && !running && !runError && (
                    <div className="flex items-center justify-center gap-2 py-8 text-[0.8125rem] text-[var(--text-muted)]">
                      <Play className="h-4 w-4" />
                      <span>
                        Напишите решение в редакторе и нажмите <code className="font-mono text-[var(--text-primary)]">Запустить (⌘↵)</code>
                      </span>
                    </div>
                  )}

                  {running && (
                    <div className="flex items-center justify-center gap-2 py-8 text-[0.8125rem] text-[var(--text-secondary)]">
                      <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
                      <span>Выполняю проверку в изолированной песочнице...</span>
                    </div>
                  )}

                  {runResult && (
                    <>
                      <div
                        className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-4 py-2.5 ${
                          runResult.passed
                            ? 'border-[var(--success-border)] bg-[var(--success-bg)] text-[var(--success-text)]'
                            : 'border-[var(--danger-border)] bg-[var(--danger-bg)] text-[var(--danger-text)]'
                        }`}
                      >
                        <div className="flex items-center gap-2 text-[0.9375rem] font-semibold">
                          {runResult.passed ? (
                            <>
                              <CheckCircle2 className="h-4 w-4" />
                              <span>Все тесты пройдены</span>
                            </>
                          ) : (
                            <>
                              <XCircle className="h-4 w-4" />
                              <span>Есть ошибки, проверьте детали ниже</span>
                            </>
                          )}
                        </div>

                        <div className="flex flex-wrap items-center gap-3 text-[0.8125rem] font-medium tabular-nums">
                          {runResult.xp_awarded > 0 && <span>+{runResult.xp_awarded} XP</span>}
                          {runResult.pure_brain_bonus && <span>Pure Brain x1.5</span>}
                          {runResult.clean_slate_cleared && <span>Clean Slate пройден</span>}
                        </div>
                      </div>

                      {runResult.new_achievements && runResult.new_achievements.length > 0 && (
                        <div className="flex flex-wrap gap-3 text-[0.8125rem] text-[var(--warning-text)]">
                          {runResult.new_achievements.map((ach) => (
                            <span key={ach.id} className="inline-flex items-center gap-1.5 font-medium">
                              <Award className="h-4 w-4" />
                              <span>Новое достижение: {ach.title}</span>
                            </span>
                          ))}
                        </div>
                      )}

                      {!runResult.passed &&
                        runResult.error_explanations &&
                        runResult.error_explanations.length > 0 && (
                          <section
                            aria-label="Разбор ошибки на русском"
                            className="rounded-lg border border-[var(--warning-border)] bg-[var(--warning-bg)] overflow-hidden"
                          >
                            <div className="flex items-center gap-2 border-b border-[var(--warning-border)] px-4 py-2 text-[0.8125rem] font-semibold text-[var(--warning-text)]">
                              <AlertTriangle className="h-4 w-4 shrink-0" />
                              <span>Разбор ошибки на русском</span>
                            </div>
                            <div className="divide-y divide-[var(--warning-border)]">
                              {runResult.error_explanations.map((item, idx) => (
                                <div key={`${item.error_type}-${idx}`} className="px-4 py-3 space-y-1.5">
                                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                                    <span className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                                      {item.headline}
                                    </span>
                                    {item.error_type && (
                                      <span className="font-mono text-[0.8125rem] text-[var(--warning-text)]">
                                        {item.error_type}
                                      </span>
                                    )}
                                  </div>
                                  <p className="text-[0.8125rem] leading-relaxed text-[var(--text-secondary)]">
                                    {item.explanation}
                                  </p>
                                  {item.what_to_check && (
                                    <p className="text-[0.8125rem] leading-relaxed text-[var(--text-primary)]">
                                      <span className="font-semibold text-[var(--warning-text)]">
                                        Что проверить:{' '}
                                      </span>
                                      {item.what_to_check}
                                    </p>
                                  )}
                                </div>
                              ))}
                            </div>
                          </section>
                        )}

                      {runResult.sql_result && (
                        <div className="space-y-3">
                          {runResult.sql_result.diff_hint && (
                            <div className="rounded-lg border border-[var(--warning-border)] bg-[var(--warning-bg)] px-3.5 py-2.5 text-[0.8125rem] text-[var(--warning-text)]">
                              <span className="font-semibold">Подсказка по SQL diff: </span>
                              {runResult.sql_result.diff_hint}
                            </div>
                          )}

                          <div className="overflow-x-auto rounded-lg border border-[var(--border-subtle)]">
                            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] bg-[var(--bg-subtle)] px-3.5 py-2 text-[0.8125rem] text-[var(--text-secondary)] tabular-nums">
                              <span className="font-medium">Результат SQL-запроса</span>
                              <span className="font-mono">Строк: {runResult.sql_result.row_count}</span>
                            </div>
                            <table className="w-full text-left font-mono text-[0.8125rem]">
                              <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-primary)]">
                                <tr>
                                  {runResult.sql_result.columns.map((col, idx) => (
                                    <th key={idx} className="px-3.5 py-2 font-semibold">
                                      {col}
                                    </th>
                                  ))}
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-[var(--border-subtle)] text-[var(--text-secondary)]">
                                {runResult.sql_result.rows.map((row, rIdx) => (
                                  <tr key={rIdx} className="hover:bg-[var(--bg-subtle)]">
                                    {row.map((cell, cIdx) => (
                                      <td key={cIdx} className="px-3.5 py-2 whitespace-nowrap">
                                        {cell === null ? (
                                          <span className="text-[var(--text-muted)] italic">NULL</span>
                                        ) : (
                                          String(cell)
                                        )}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}

                      {runResult.tests && runResult.tests.length > 0 && (
                        <div className="divide-y divide-[var(--border-subtle)] rounded-lg border border-[var(--border-subtle)]">
                          {runResult.tests.map((t, idx) => (
                            <div key={idx} className="flex items-start gap-2.5 px-3.5 py-2.5 text-[0.8125rem]">
                              {t.passed ? (
                                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[var(--success-text)]" />
                              ) : (
                                <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--danger-text)]" />
                              )}
                              <div className="min-w-0 flex-1">
                                <div className="font-mono text-[var(--text-primary)] break-words">
                                  {t.name}
                                </div>
                                {t.message && (
                                  <div className="mt-1 font-mono text-[0.8125rem] text-[var(--danger-text)] whitespace-pre-wrap">
                                    {t.message}
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}

                      {(runResult.stdout || runResult.stderr) && (
                        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] p-3.5">
                          <div className="mb-1.5 font-mono text-[0.8125rem] text-[var(--text-muted)]">
                            stdout / stderr
                          </div>
                          <pre className="overflow-x-auto font-mono text-[0.8125rem] leading-relaxed text-[var(--text-primary)] whitespace-pre-wrap">
                            {[runResult.stdout, runResult.stderr].filter(Boolean).join('\n')}
                          </pre>
                        </div>
                      )}
                    </>
                  )}
                </div>
              )}

              {/* TAB: Hints */}
              {bottomTab === 'hints' && (
                <div className="space-y-4">
                  <p className="text-[0.8125rem] text-[var(--text-secondary)] tabular-nums">
                    Открытие подсказки снижает максимальный XP за урок. Текущий множитель:{' '}
                    <strong className="font-mono text-[var(--text-primary)]">
                      x{lesson.max_xp_multiplier.toFixed(2)}
                    </strong>
                  </p>

                  <div className="divide-y divide-[var(--border-subtle)] rounded-lg border border-[var(--border-subtle)]">
                    {HINT_PENALTIES.map((hp) => {
                      const unlocked = lesson.unlocked_hints.find((h) => h.level === hp.level);
                      const prevUnlocked =
                        hp.level === 1 ||
                        lesson.unlocked_hints.some((h) => h.level === hp.level - 1);

                      return (
                        <div key={hp.level} className="p-4 space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div>
                              <div className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                                {hp.label}
                              </div>
                              <div className="text-[0.8125rem] text-[var(--text-muted)]">{hp.desc}</div>
                            </div>

                            {!unlocked && (
                              <button
                                type="button"
                                disabled={!prevUnlocked || unlockingHint !== null}
                                onClick={() => handleUnlockHint(hp.level)}
                                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-1.5 text-[0.8125rem] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
                              >
                                {unlockingHint === hp.level ? (
                                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                                ) : (
                                  <HelpCircle className="h-3.5 w-3.5 text-[var(--accent)]" />
                                )}
                                <span>
                                  {prevUnlocked ? 'Открыть' : `Сначала уровень ${hp.level - 1}`}
                                </span>
                              </button>
                            )}
                          </div>

                          {unlocked && (
                            <div className="pt-2 border-t border-[var(--border-subtle)]">
                              <div className="text-[0.8125rem] font-semibold text-[var(--text-primary)] mb-1">
                                {unlocked.title}
                              </div>
                              <MarkdownView content={unlocked.content} />
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* TAB: Reference Solution */}
              {bottomTab === 'solution' && (
                <div className="space-y-3">
                  {lesson.solution_unlocked && lesson.reference_solution ? (
                    <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)] overflow-hidden">
                      <div className="flex items-center justify-between border-b border-[var(--border-subtle)] bg-[var(--bg-subtle)] px-4 py-2 text-[0.8125rem]">
                        <span className="font-semibold text-[var(--text-primary)]">
                          Эталонное решение
                        </span>
                        <button
                          type="button"
                          onClick={async () => {
                            await navigator.clipboard.writeText(lesson.reference_solution || '');
                            setCopiedSolution(true);
                            setTimeout(() => setCopiedSolution(false), 1800);
                          }}
                          className="inline-flex items-center gap-1.5 text-[var(--accent)] hover:underline cursor-pointer"
                        >
                          <Copy className="h-3.5 w-3.5" />
                          <span>{copiedSolution ? 'Скопировано' : 'Копировать'}</span>
                        </button>
                      </div>
                      <pre className="overflow-x-auto p-4 font-mono text-[0.8125rem] leading-relaxed text-[var(--text-primary)]">
                        {lesson.reference_solution}
                      </pre>
                    </div>
                  ) : (
                    <div className="py-6 text-center space-y-3 max-w-md mx-auto">
                      <Lock className="mx-auto h-5 w-5 text-[var(--text-muted)]" />
                      <div className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                        Эталонное решение скрыто
                      </div>
                      <p className="text-[0.8125rem] leading-relaxed text-[var(--text-secondary)]">
                        {lesson.can_unlock_solution || lesson.status === 'passed' || lesson.attempts >= 3
                          ? 'Доступ открыт. Просмотр до сдачи отключит бонус Pure Brain x1.5, включит Clean Slate и назначит повтор FSRS через 1 день.'
                          : `Чтобы открыть эталон, сначала решите задачу или сделайте хотя бы 3 попытки запуска (сейчас: ${lesson.attempts}/3).`}
                      </p>
                      <button
                        type="button"
                        disabled={
                          unlockingSolution ||
                          (!lesson.can_unlock_solution &&
                            lesson.status !== 'passed' &&
                            lesson.attempts < 3)
                        }
                        onClick={handleUnlockSolution}
                        className="inline-flex items-center gap-2 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-4 py-2 text-[0.8125rem] font-semibold text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
                      >
                        {unlockingSolution ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Unlock className="h-3.5 w-3.5" />
                        )}
                        <span>Открыть эталон</span>
                      </button>
                    </div>
                  )}
                </div>
              )}

              {/* TAB: AI Playground (M8-M10) */}
              {bottomTab === 'playground' && isAiPlaygroundModule && (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[0.8125rem]">
                    <span className="font-semibold text-[var(--text-primary)]">
                      AI Playground ({aiMode === 'mock' ? 'Mock' : aiMode === 'gemini' ? 'Gemini AI Studio' : 'Local GGUF'})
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
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
