import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  CheckCircle2,
  Eye,
  Loader2,
} from 'lucide-react';
import { api } from '../api/client';
import type { DueReviewItem, ReviewRating } from '../types/api';
import { ModalDialog } from './ModalDialog';

interface WarmupModalProps {
  initialReviews: DueReviewItem[];
  onClose: () => void;
  onCompleted: () => void;
  onOpenLesson: (lessonId: string) => void;
}

const RATINGS: { rating: ReviewRating; label: string; hint: string }[] = [
  { rating: 'again', label: 'Снова', hint: 'Через 1 дн.' },
  { rating: 'hard', label: 'Трудно', hint: 'Со скрипом' },
  { rating: 'good', label: 'Хорошо', hint: 'Уверенно' },
  { rating: 'easy', label: 'Легко', hint: 'Моментально' },
];

export const WarmupModal: React.FC<WarmupModalProps> = ({
  initialReviews,
  onClose,
  onCompleted,
  onOpenLesson,
}) => {
  const [reviews, setReviews] = useState<DueReviewItem[]>(initialReviews);
  const [loading, setLoading] = useState(true);
  const [index, setIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [earnedXp, setEarnedXp] = useState(0);
  const [doneCount, setDoneCount] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getReviews()
      .then((res) => {
        if (active && Array.isArray(res.due_reviews)) {
          setReviews(res.due_reviews);
        }
      })
      .catch(() => {
        // fallback to initialReviews
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const current = reviews[index] ?? null;

  const handleRate = async (rating: ReviewRating) => {
    if (!current || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.completeReview(current.lesson_id, rating);
      setEarnedXp((prev) => prev + (res.xp_awarded ?? 25));
      setDoneCount((prev) => prev + 1);
      setRevealed(false);
      setIndex((prev) => prev + 1);
      onCompleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось сохранить оценку FSRS');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ModalDialog
      title="Разминка памяти (Active Recall · FSRS)"
      subtitle="Вспомните ответ до раскрытия карточки (+25 XP за проверку)"
      maxWidthClass="max-w-2xl"
      onClose={onClose}
    >
      {loading ? (
        <div className="flex items-center justify-center py-14 gap-2 text-[0.9375rem] text-[var(--text-muted)]">
          <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
          <span>Загрузка карточек FSRS...</span>
        </div>
      ) : !current ? (
        <div className="py-10 text-center space-y-3 max-w-md mx-auto">
          <CheckCircle2 className="mx-auto h-7 w-7 text-[var(--success-text)]" />
          <h2 className="text-[1.125rem] font-semibold text-[var(--text-primary)]">
            {doneCount > 0
              ? `Разминка завершена (повторено: ${doneCount})`
              : 'На сегодня повторений нет'}
          </h2>
          <p className="text-[0.9375rem] leading-relaxed text-[var(--text-secondary)]">
            {doneCount > 0
              ? `Заработано +${earnedXp} XP. Интервалы FSRS обновлены.`
              : 'Проходите новые уроки в программе — они автоматически попадают в очередь повторений (1 → 3 → 7 → 21 день).'}
          </p>
          <button
            type="button"
            onClick={onClose}
            className="mt-2 rounded-lg bg-[var(--accent-fill)] px-4 py-2 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] hover:bg-[var(--accent-fill-hover)] cursor-pointer"
          >
            Вернуться к обучению
          </button>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[0.8125rem] text-[var(--text-muted)] tabular-nums">
            <span className="font-medium text-[var(--text-primary)]">
              {current.module_code} · {current.title}
            </span>
            <span className="font-mono">
              Карточка {index + 1} / {reviews.length} · интервал {current.interval_days} дн.
            </span>
          </div>

          <div className="space-y-1.5">
            <h2 className="text-[0.8125rem] font-medium text-[var(--text-muted)]">
              Вопрос с собеседования
            </h2>
            <p className="text-[1.125rem] font-medium leading-snug text-[var(--text-primary)]">
              {current.interview_question}
            </p>
          </div>

          {!revealed ? (
            <button
              type="button"
              onClick={() => setRevealed(true)}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] py-3 text-[0.8125rem] font-semibold text-[var(--text-primary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] cursor-pointer"
            >
              <Eye className="h-4 w-4 text-[var(--accent)]" />
              <span>Показать эталонный ответ</span>
            </button>
          ) : (
            <div className="space-y-5">
              <div className="border-l-2 border-[var(--success-text)] bg-[var(--success-bg)] px-4 py-3.5 rounded-r-lg space-y-1">
                <div className="text-[0.8125rem] font-semibold text-[var(--success-text)]">
                  Эталонный ответ
                </div>
                <p className="text-[0.9375rem] leading-relaxed text-[var(--text-primary)] whitespace-pre-wrap">
                  {current.ideal_answer}
                </p>
              </div>

              {error && (
                <div className="rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] p-3 text-[0.8125rem] text-[var(--danger-text)]">
                  {error}
                </div>
              )}

              <div>
                <div className="mb-2 text-[0.8125rem] text-[var(--text-secondary)]">
                  Оцените, насколько легко вспомнили ответ:
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 rounded-lg border border-[var(--border-subtle)] divide-y sm:divide-y-0 sm:divide-x divide-[var(--border-subtle)] overflow-hidden">
                  {RATINGS.map((r) => (
                    <button
                      key={r.rating}
                      type="button"
                      disabled={submitting}
                      onClick={() => handleRate(r.rating)}
                      className="bg-[var(--bg-surface)] px-3 py-2.5 text-left transition-colors duration-150 hover:bg-[var(--bg-subtle)] cursor-pointer disabled:opacity-50"
                    >
                      <div className="text-[0.8125rem] font-semibold text-[var(--text-primary)]">
                        {r.label}
                      </div>
                      <div className="text-[0.8125rem] text-[var(--text-muted)]">{r.hint}</div>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          <div className="flex justify-end pt-2 border-t border-[var(--border-subtle)]">
            <button
              type="button"
              onClick={() => {
                onClose();
                onOpenLesson(current.lesson_id);
              }}
              className="inline-flex items-center gap-1 text-[0.8125rem] font-medium text-[var(--accent)] hover:underline cursor-pointer"
            >
              <span>Открыть этот урок в студии</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}
    </ModalDialog>
  );
};
