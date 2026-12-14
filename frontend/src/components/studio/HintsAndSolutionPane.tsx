import React, { useState } from 'react';
import { Copy, HelpCircle, Loader2, Lock, Unlock } from 'lucide-react';
import type { LessonDetail } from '../../types/api';
import { MarkdownView } from '../MarkdownView';

const HINT_PENALTIES = [
  { level: 1, pct: 15, label: 'Уровень 1: Направление', desc: 'Подсказка по алгоритму (-15% XP)' },
  { level: 2, pct: 30, label: 'Уровень 2: Структура', desc: 'Сигнатура и ключевые шаги (-30% XP)' },
  { level: 3, pct: 50, label: 'Уровень 3: Почти код', desc: 'Детальный план реализации (-50% XP)' },
];

interface HintsPaneProps {
  lesson: LessonDetail;
  unlockingHint: number | null;
  onUnlockHint: (level: number) => void;
}

export const HintsPane: React.FC<HintsPaneProps> = ({
  lesson,
  unlockingHint,
  onUnlockHint,
}) => {
  return (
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
                    onClick={() => onUnlockHint(hp.level)}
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
  );
};

interface SolutionPaneProps {
  lesson: LessonDetail;
  unlockingSolution: boolean;
  onUnlockSolution: () => void;
}

export const SolutionPane: React.FC<SolutionPaneProps> = ({
  lesson,
  unlockingSolution,
  onUnlockSolution,
}) => {
  const [copiedSolution, setCopiedSolution] = useState(false);
  const isPassed = lesson.status === 'passed' || lesson.status === 'completed';

  return (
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
            {lesson.can_unlock_solution || isPassed || lesson.attempts >= 3
              ? 'Доступ открыт. Просмотр до сдачи отключит бонус Pure Brain x1.5, включит Clean Slate и назначит повтор FSRS через 1 день.'
              : `Чтобы открыть эталон, сначала решите задачу или сделайте хотя бы 3 попытки запуска (сейчас: ${lesson.attempts}/3).`}
          </p>
          <button
            type="button"
            disabled={
              unlockingSolution ||
              (!lesson.can_unlock_solution && !isPassed && lesson.attempts < 3)
            }
            onClick={onUnlockSolution}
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
  );
};
