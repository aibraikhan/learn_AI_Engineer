import React, { useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  Brain,
  ChevronDown,
  Cpu,
  Lock,
  Moon,
  ShieldCheck,
  Sun,
  Trophy,
} from 'lucide-react';
import type { ResolvedColorScheme } from '../hooks/useColorScheme';
import type { AIMode, UserProfile } from '../types/api';

interface HudHeaderProps {
  profile: UserProfile | null;
  dueReviewCount: number;
  activeView: 'roadmap' | 'studio';
  hasActiveLesson: boolean;
  resolvedScheme: ResolvedColorScheme;
  onToggleScheme: () => void;
  onNavigate: (view: 'roadmap' | 'studio') => void;
  onOpenWarmup: () => void;
  onOpenNotebook: () => void;
  onOpenAISettings: () => void;
  onOpenSecurity: () => void;
}

const AI_MODE_TEXT: Record<AIMode, string> = {
  mock: 'AI: Mock',
  gemini: 'AI: Gemini',
  local_gguf: 'AI: GGUF',
};

export const HudHeader: React.FC<HudHeaderProps> = ({
  profile,
  dueReviewCount,
  activeView,
  hasActiveLesson,
  resolvedScheme,
  onToggleScheme,
  onNavigate,
  onOpenWarmup,
  onOpenNotebook,
  onOpenAISettings,
  onOpenSecurity,
}) => {
  const [achievementsOpen, setAchievementsOpen] = useState(false);
  const popoverRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setAchievementsOpen(false);
      }
    };
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setAchievementsOpen(false);
      }
    };
    if (achievementsOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleKey);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKey);
    };
  }, [achievementsOpen]);

  const unlockedCount = profile?.achievements.filter((a) => a.unlocked).length ?? 0;
  const totalAchievements = profile?.achievements.length ?? 0;
  const aiLabel = AI_MODE_TEXT[profile?.ai_mode ?? 'mock'] ?? 'AI: Mock';

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 sm:px-6 py-2.5">
        {/* Left: Strong Brand Masthead + Connected Segmented Switcher */}
        <div className="flex items-center gap-4 min-w-0">
          <button
            type="button"
            onClick={() => onNavigate('roadmap')}
            className="text-left text-[1.0625rem] font-semibold tracking-[-0.02em] text-[var(--text-primary)] hover:text-[var(--accent)] transition-colors duration-150 cursor-pointer whitespace-nowrap"
          >
            AI Engineer Forge
          </button>

          <nav
            aria-label="Основные разделы"
            className="inline-flex items-center rounded-lg bg-[var(--bg-subtle)] p-0.5 border border-[var(--border-subtle)]"
          >
            <button
              type="button"
              onClick={() => onNavigate('roadmap')}
              aria-current={activeView === 'roadmap' ? 'page' : undefined}
              className={`rounded-md px-3 py-1 text-[0.8125rem] font-medium transition-colors duration-150 cursor-pointer ${
                activeView === 'roadmap'
                  ? 'bg-[var(--bg-surface)] text-[var(--text-primary)] shadow-xs'
                  : 'text-[var(--text-muted)] hover:text-[var(--text-primary)]'
              }`}
            >
              Программа
            </button>
            <button
              type="button"
              disabled={!hasActiveLesson}
              onClick={() => hasActiveLesson && onNavigate('studio')}
              aria-current={activeView === 'studio' ? 'page' : undefined}
              className={`rounded-md px-3 py-1 text-[0.8125rem] font-medium transition-colors duration-150 ${
                activeView === 'studio'
                  ? 'bg-[var(--bg-surface)] text-[var(--text-primary)] shadow-xs cursor-pointer'
                  : hasActiveLesson
                    ? 'text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer'
                    : 'text-[var(--text-muted)] opacity-45 cursor-not-allowed'
              }`}
            >
              Студия
            </button>
          </nav>
        </div>

        {/* Right: Quiet Typographic Metrics + Utility Actions */}
        <div className="flex flex-wrap items-center gap-1 sm:gap-2 text-[0.8125rem]">
          {profile && (
            <div className="hidden lg:flex items-center gap-3 pr-3 mr-1 border-r border-[var(--border-subtle)] text-[var(--text-secondary)] tabular-nums">
              <span title={profile.rank_title}>
                <strong className="font-semibold text-[var(--text-primary)]">{profile.rank_code}</strong>{' '}
                · {profile.xp} XP
              </span>
              <span title="Решено без подсказок и без просмотра эталона (x1.5 XP)">
                Pure Brain: <strong className="font-semibold text-[var(--text-primary)]">{profile.pure_brain_count}</strong>
              </span>
              <span title="Текущая серия дней обучения">
                Серия: <strong className="font-semibold text-[var(--text-primary)]">{profile.streak_days} дн.</strong>
              </span>
            </div>
          )}

          <button
            type="button"
            onClick={onOpenWarmup}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-medium text-[var(--text-secondary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] cursor-pointer tabular-nums"
          >
            <Brain className="h-4 w-4 text-[var(--accent)]" />
            <span>Разминка</span>
            {dueReviewCount > 0 && (
              <span className="font-semibold text-[var(--accent)]">({dueReviewCount})</span>
            )}
          </button>

          <button
            type="button"
            onClick={onOpenNotebook}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-medium text-[var(--text-secondary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] cursor-pointer tabular-nums"
          >
            <BookOpen className="h-4 w-4 text-[var(--text-muted)]" />
            <span>
              Тетрадь ({profile?.notebooks_logged ?? 0}/{profile?.total_notebooks ?? 40})
            </span>
          </button>

          {/* Achievements Popover */}
          <div className="relative" ref={popoverRef}>
            <button
              type="button"
              onClick={() => setAchievementsOpen((v) => !v)}
              aria-expanded={achievementsOpen}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-medium text-[var(--text-secondary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] cursor-pointer tabular-nums"
            >
              <Trophy className="h-4 w-4 text-[var(--text-muted)]" />
              <span>
                {unlockedCount}/{totalAchievements}
              </span>
              <ChevronDown className="h-3.5 w-3.5 text-[var(--text-muted)]" />
            </button>

            {achievementsOpen && (
              <div className="absolute right-0 mt-2 w-80 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] shadow-xl z-50 overflow-hidden">
                <div className="flex items-center justify-between border-b border-[var(--border-subtle)] px-4 py-3">
                  <span className="text-[0.9375rem] font-semibold text-[var(--text-primary)]">
                    Достижения ({unlockedCount}/{totalAchievements})
                  </span>
                  <span className="text-[0.8125rem] font-medium text-[var(--text-muted)] tabular-nums">
                    {profile?.rank_code}
                  </span>
                </div>
                <div className="max-h-72 divide-y divide-[var(--border-subtle)] overflow-y-auto">
                  {profile?.achievements.map((ach) => (
                    <div
                      key={ach.id}
                      className={`px-4 py-3 ${ach.unlocked ? '' : 'opacity-65'}`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[0.8125rem] font-semibold text-[var(--text-primary)]">
                          {ach.title}
                        </span>
                        {ach.unlocked ? (
                          <Trophy className="h-3.5 w-3.5 shrink-0 text-[var(--accent)]" />
                        ) : (
                          <Lock className="h-3.5 w-3.5 shrink-0 text-[var(--text-muted)]" />
                        )}
                      </div>
                      <p className="mt-1 text-[0.8125rem] leading-snug text-[var(--text-muted)]">
                        {ach.description}
                      </p>
                    </div>
                  ))}
                  {(!profile || profile.achievements.length === 0) && (
                    <div className="py-6 text-center text-[0.8125rem] text-[var(--text-muted)]">
                      Нет данных о достижениях
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={onOpenAISettings}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] px-2.5 py-1.5 font-medium text-[var(--text-secondary)] transition-colors duration-150 hover:border-[var(--border-control)] hover:text-[var(--text-primary)] cursor-pointer"
          >
            <Cpu className="h-3.5 w-3.5 text-[var(--accent)]" />
            <span>{aiLabel}</span>
          </button>

          <button
            type="button"
            onClick={onOpenSecurity}
            title="Безопасность, Chain-of-Custody и бэкап прогресса"
            aria-label="Безопасность и бэкап"
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-medium text-[var(--text-secondary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] cursor-pointer"
          >
            <ShieldCheck className="h-4 w-4 text-[var(--accent)]" />
            <span className="hidden xl:inline">Защита</span>
          </button>

          <button
            type="button"
            onClick={onToggleScheme}
            aria-label={
              resolvedScheme === 'dark'
                ? 'Переключить на светлую бумажную тему'
                : 'Переключить на спокойную тёмную тему'
            }
            title={
              resolvedScheme === 'dark'
                ? 'Светлая тема (Бумага)'
                : 'Тёмная тема (Графит)'
            }
            className="inline-flex items-center justify-center rounded-lg border border-[var(--border-subtle)] p-1.5 text-[var(--text-secondary)] transition-colors duration-150 hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] cursor-pointer"
          >
            {resolvedScheme === 'dark' ? (
              <Sun className="h-4 w-4" />
            ) : (
              <Moon className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>
    </header>
  );
};
