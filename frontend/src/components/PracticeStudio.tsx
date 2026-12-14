import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ChevronLeft,
  Loader2,
  Lock,
  Unlock,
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
import { AiPlaygroundPane } from './studio/AiPlaygroundPane';
import { CodeEditorPane } from './studio/CodeEditorPane';
import { HintsPane, SolutionPane } from './studio/HintsAndSolutionPane';
import { LessonTheoryPane, type LeftTab } from './studio/LessonTheoryPane';
import { TestResultsPane } from './studio/TestResultsPane';

interface PracticeStudioProps {
  lessonId: string;
  aiMode: AIMode;
  resolvedScheme: ResolvedColorScheme;
  onBackToRoadmap: () => void;
  onSelectLesson: (lessonId: string) => void;
  onProfileUpdated: (profile?: UserProfile) => void;
  onOpenAISettings: () => void;
}

type BottomTab = 'output' | 'hints' | 'solution' | 'playground';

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

  const [notebookPage, setNotebookPage] = useState('');
  const [notebookSummary, setNotebookSummary] = useState('');
  const [savingNotebook, setSavingNotebook] = useState(false);
  const [notebookMsg, setNotebookMsg] = useState<string | null>(null);
  const [interviewRevealed, setInterviewRevealed] = useState(false);

  const [unlockingHint, setUnlockingHint] = useState<number | null>(null);
  const [unlockingSolution, setUnlockingSolution] = useState(false);
  const [resettingCleanSlate, setResettingCleanSlate] = useState(false);

  const codeRef = useRef(code);
  codeRef.current = code;

  const lessonRef = useRef(lesson);
  lessonRef.current = lesson;

  const draftTimerRef = useRef<number | null>(null);
  const skipNextDraftRef = useRef(false);

  const isAiPlaygroundModule = useMemo(() => {
    if (!lesson) return false;
    if (lesson.ai_setup_required !== undefined && lesson.ai_setup_required !== null) {
      return Boolean(lesson.ai_setup_required && lesson.ai_setup_required !== 'none');
    }
    return ['M10', 'M11', 'M12', 'M13', 'M14', 'M15'].includes(lesson.module_code.toUpperCase());
  }, [lesson]);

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
      setLesson((prev) => (prev ? { ...prev, notebook_entry: res.notebook_entry } : prev));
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
  const isPassed = lesson.status === 'passed' || lesson.status === 'completed';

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

          {isPassed && (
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
        <LessonTheoryPane
          lesson={lesson}
          leftTab={leftTab}
          onChangeTab={setLeftTab}
          notebookPage={notebookPage}
          notebookSummary={notebookSummary}
          savingNotebook={savingNotebook}
          notebookMsg={notebookMsg}
          onNotebookPageChange={setNotebookPage}
          onNotebookSummaryChange={setNotebookSummary}
          onSaveNotebook={handleSaveNotebook}
          interviewRevealed={interviewRevealed}
          onRevealInterview={() => setInterviewRevealed(true)}
        />

        {/* RIGHT PANE */}
        <div className="flex flex-1 flex-col min-h-0 min-w-0 bg-[var(--bg-surface)] lg:overflow-hidden">
          <CodeEditorPane
            lessonType={lesson.lesson_type}
            code={code}
            draftStatus={draftStatus}
            hardcoreMode={hardcoreMode}
            running={running}
            cleanSlateRequired={lesson.clean_slate_required}
            resettingCleanSlate={resettingCleanSlate}
            resolvedScheme={resolvedScheme}
            onChangeCode={setCode}
            onToggleHardcore={setHardcoreMode}
            onResetDraft={handleResetDraft}
            onResetCleanSlate={handleResetCleanSlate}
            onRun={handleRun}
          />

          {/* RIGHT BOTTOM: Tests/Output, Hints, Solution, AI Playground */}
          <div className="flex flex-1 min-h-[200px] lg:min-h-0 flex-col bg-[var(--bg-surface)] lg:overflow-hidden">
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

            <div className="flex-1 min-h-0 overflow-y-auto p-4 sm:p-5">
              {bottomTab === 'output' && (
                <TestResultsPane
                  running={running}
                  runError={runError}
                  runResult={runResult}
                />
              )}

              {bottomTab === 'hints' && (
                <HintsPane
                  lesson={lesson}
                  unlockingHint={unlockingHint}
                  onUnlockHint={handleUnlockHint}
                />
              )}

              {bottomTab === 'solution' && (
                <SolutionPane
                  lesson={lesson}
                  unlockingSolution={unlockingSolution}
                  onUnlockSolution={handleUnlockSolution}
                />
              )}

              {bottomTab === 'playground' && isAiPlaygroundModule && (
                <AiPlaygroundPane
                  lessonId={lesson.id}
                  aiMode={aiMode}
                  onOpenAISettings={onOpenAISettings}
                />
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
