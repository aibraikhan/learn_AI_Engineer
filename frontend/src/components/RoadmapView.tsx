import React, { useMemo } from 'react';
import {
  ArrowRight,
  BookMarked,
  Brain,
  CheckCircle2,
  Circle,
  Clock,
  FolderGit2,
  Play,
} from 'lucide-react';
import type {
  BossBlueprint,
  DifficultyLevel,
  RecommendedNext,
  RoadmapModule,
  UserProfile,
} from '../types/api';

const DIFFICULTY_SHORT_LABELS: Record<DifficultyLevel, string> = {
  beginner: 'База',
  intermediate: 'Средний',
  advanced: 'Продв.',
};

function isAiSetupModule(mod: RoadmapModule): boolean {
  return Boolean(mod.ai_setup_required) && mod.ai_setup_required !== 'none';
}

function parseModuleNumber(code: string): number | null {
  const match = /^M(\d+)$/i.exec(code.trim());
  return match ? Number.parseInt(match[1], 10) : null;
}

function formatModuleCodes(mods: RoadmapModule[]): string {
  const codes = mods.map((m) => m.code);
  if (codes.length <= 1) return codes[0] ?? '';

  const nums = codes.map(parseModuleNumber);
  const allNumeric = nums.every((n): n is number => n !== null);
  const isContiguous =
    allNumeric && nums.every((n, idx) => idx === 0 || n === nums[idx - 1] + 1);

  return isContiguous ? `${codes[0]}–${codes[codes.length - 1]}` : codes.join(', ');
}

function buildAiGuidanceText(modules: RoadmapModule[]): string {
  if (modules.length === 0) {
    return 'В базовых модулях внешние ключи не требуются. В AI-модулях можно подключить бесплатный Google AI Studio или локальный GGUF (автотесты работают в офлайн-режиме Mock).';
  }

  const sorted = [...modules].sort((a, b) => a.order - b.order);
  const noKeyMods = sorted.filter((m) => !isAiSetupModule(m));
  const aiMods = sorted.filter((m) => isAiSetupModule(m));

  const noKeyPart =
    noKeyMods.length === 1
      ? `В модуле ${noKeyMods[0].code} внешние ключи не требуются.`
      : noKeyMods.length > 1
        ? `В модулях ${formatModuleCodes(noKeyMods)} внешние ключи не требуются.`
        : '';

  let aiPart = '';
  if (aiMods.length === 1) {
    aiPart = `В модуле ${aiMods[0].code} можно подключить бесплатный Google AI Studio или локальный GGUF (автотесты работают в офлайн-режиме Mock).`;
  } else if (aiMods.length > 1) {
    const tailSlice = sorted.slice(sorted.length - aiMods.length);
    const isContiguousTail = tailSlice.every((m, idx) => m.id === aiMods[idx].id);
    const prefix = isContiguousTail
      ? `С модуля ${aiMods[0].code}`
      : `В модулях ${formatModuleCodes(aiMods)}`;
    aiPart = `${prefix} можно подключить бесплатный Google AI Studio или локальный GGUF (автотесты работают в офлайн-режиме Mock).`;
  } else {
    aiPart = 'Все автотесты работают локально в офлайн-режиме Mock.';
  }

  return [noKeyPart, aiPart].filter(Boolean).join(' ');
}

interface RoadmapViewProps {
  modules: RoadmapModule[];
  profile: UserProfile | null;
  recommendedNext: RecommendedNext | null;
  onSelectLesson: (lessonId: string) => void;
  onOpenBoss: (module: RoadmapModule, boss: BossBlueprint) => void;
  onOpenAISettings: () => void;
}

export const RoadmapView: React.FC<RoadmapViewProps> = ({
  modules,
  profile,
  recommendedNext,
  onSelectLesson,
  onOpenBoss,
  onOpenAISettings,
}) => {
  const aiGuidanceText = useMemo(() => buildAiGuidanceText(modules), [modules]);

  return (
    <div className="mx-auto max-w-[1200px] px-4 sm:px-6 py-8 space-y-8">
      {/* Direct Workspace Header (no marketing hero card or decorative pills) */}
      <section className="flex flex-col gap-5 border-b border-[var(--border-subtle)] pb-6 lg:flex-row lg:items-end lg:justify-between">
        <div className="space-y-2 max-w-2xl">
          <h1 className="text-[1.625rem] font-semibold tracking-[-0.025em] leading-tight text-[var(--text-primary)]">
            Программа обучения: Python Backend к AI Engineer
          </h1>
          <p className="text-[0.9375rem] leading-relaxed text-[var(--text-secondary)] max-w-[65ch]">
            Практика кода руками без автодополнения ИИ, схемы в бумажную тетрадь и закрепление материала по расписанию FSRS.
          </p>
          {profile && (
            <div className="pt-1 flex flex-wrap items-center gap-x-5 gap-y-1 text-[0.8125rem] text-[var(--text-muted)] tabular-nums">
              <span>
                Уроки:{' '}
                <strong className="font-semibold text-[var(--text-primary)]">
                  {profile.lessons_completed}/{profile.total_lessons}
                </strong>
              </span>
              <span>
                Проекты модулей:{' '}
                <strong className="font-semibold text-[var(--text-primary)]">
                  {profile.bosses_completed}/{profile.total_bosses}
                </strong>
              </span>
              <span>
                Схемы в тетради:{' '}
                <strong className="font-semibold text-[var(--text-primary)]">
                  {profile.notebooks_logged}/{profile.total_notebooks}
                </strong>
              </span>
              <span>
                Уровень:{' '}
                <strong className="font-semibold text-[var(--text-primary)]">
                  {profile.rank_code} · {profile.rank_title}
                </strong>
              </span>
            </div>
          )}
        </div>

        {/* Single Clear Primary CTA */}
        <div className="shrink-0">
          {recommendedNext ? (
            <div className="flex flex-col items-start lg:items-end gap-1.5">
              <span className="text-[0.8125rem] text-[var(--text-muted)]">
                Следующий урок · {recommendedNext.module_code} · ~{recommendedNext.estimated_minutes} мин
              </span>
              <button
                type="button"
                onClick={() => onSelectLesson(recommendedNext.lesson_id)}
                className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent-fill)] px-4 py-2.5 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] transition-colors duration-150 hover:bg-[var(--accent-fill-hover)] cursor-pointer"
              >
                <Play className="h-3.5 w-3.5 fill-current" />
                <span>Продолжить: {recommendedNext.title}</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <p className="text-[0.8125rem] font-medium text-[var(--success-text)]">
              Все уроки пройдены. Откройте проекты модулей или разминку памяти.
            </p>
          )}
        </div>
      </section>

      {/* Quiet One-Line Guidance Note */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-[var(--bg-subtle)] px-4 py-3 text-[0.8125rem] text-[var(--text-secondary)]">
        <p>{aiGuidanceText}</p>
        <button
          type="button"
          onClick={onOpenAISettings}
          className="shrink-0 font-semibold text-[var(--accent)] hover:underline cursor-pointer"
        >
          Настроить AI-движок
        </button>
      </div>

      {/* Modules List (clean sheets with hairline row dividers, zero nested cards) */}
      <div className="space-y-6">
        {modules.map((mod) => {
          const pct =
            mod.total_lessons > 0
              ? Math.round((mod.completed_lessons / mod.total_lessons) * 100)
              : 0;
          const needsAiSetup = isAiSetupModule(mod);

          return (
            <section
              key={mod.id}
              className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] overflow-hidden"
            >
              {/* Module Sheet Header */}
              <div className="flex flex-col gap-3 border-b border-[var(--border-subtle)] px-5 py-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-1">
                  <h2 className="text-[1.125rem] font-semibold tracking-[-0.015em] text-[var(--text-primary)]">
                    {mod.code} · {mod.title}
                  </h2>
                  <p className="text-[0.9375rem] text-[var(--text-secondary)] max-w-[65ch]">
                    {mod.subtitle}
                  </p>
                  <p className="text-[0.8125rem] text-[var(--text-muted)]">
                    Открывает {mod.grade_unlocked}
                    {mod.skills && mod.skills.length > 0 && ` · ${mod.skills.join(' · ')}`}
                    {needsAiSetup ? ' · Поддержка Gemini / GGUF' : ' · Без API-ключей'}
                  </p>
                </div>

                <div className="sm:min-w-[160px] sm:text-right shrink-0">
                  <div className="text-[0.8125rem] text-[var(--text-muted)] tabular-nums">
                    Прогресс: <strong className="font-semibold text-[var(--text-primary)]">{mod.completed_lessons}/{mod.total_lessons}</strong>
                  </div>
                  <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[var(--bg-subtle)]">
                    <div
                      className="h-full rounded-full bg-[var(--accent-fill)] transition-[width] duration-300"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              </div>

              {/* Lessons Hairline List */}
              <div className="divide-y divide-[var(--border-subtle)]">
                {mod.lessons.map((lesson) => {
                  const isPassed = lesson.status === 'passed' || lesson.status === 'completed';
                  const isInProgress = lesson.status === 'in_progress';
                  const isPureBrain = isPassed && lesson.hints_used === 0;

                  return (
                    <button
                      key={lesson.id}
                      type="button"
                      onClick={() => onSelectLesson(lesson.id)}
                      className="group flex w-full items-center justify-between gap-4 px-5 py-3.5 text-left transition-colors duration-150 hover:bg-[var(--bg-subtle)] cursor-pointer"
                    >
                      <div className="flex items-center gap-3.5 min-w-0">
                        {isPassed ? (
                          <CheckCircle2 className="h-4 w-4 shrink-0 text-[var(--success-text)]" />
                        ) : isInProgress ? (
                          <Clock className="h-4 w-4 shrink-0 text-[var(--accent)]" />
                        ) : (
                          <Circle className="h-4 w-4 shrink-0 text-[var(--border-control)] group-hover:text-[var(--text-secondary)]" />
                        )}

                        <span className="font-mono text-[0.8125rem] text-[var(--text-muted)] tabular-nums shrink-0">
                          {mod.code}-{String(lesson.order).padStart(2, '0')}
                        </span>

                        <span className="truncate text-[0.9375rem] font-medium text-[var(--text-primary)] group-hover:text-[var(--accent)]">
                          {lesson.title}
                        </span>
                      </div>

                      <div className="flex items-center gap-3 shrink-0 text-[0.8125rem] text-[var(--text-muted)] tabular-nums">
                        {isPureBrain && (
                          <span title="Решено без подсказок (Pure Brain x1.5)">
                            <Brain className="h-3.5 w-3.5 text-[var(--success-text)]" />
                          </span>
                        )}
                        {lesson.notebook_done && (
                          <span title="Конспект записан в тетрадь">
                            <BookMarked className="h-3.5 w-3.5 text-[var(--warning-text)]" />
                          </span>
                        )}
                        {lesson.difficulty && DIFFICULTY_SHORT_LABELS[lesson.difficulty] && (
                          <span className="hidden sm:inline text-[var(--text-muted)]">
                            {DIFFICULTY_SHORT_LABELS[lesson.difficulty]}
                          </span>
                        )}
                        <span className="hidden sm:inline font-mono">
                          {lesson.lesson_type === 'sql' ? 'SQL' : 'Python'}
                        </span>
                        <span className="font-mono">
                          +{lesson.best_xp > 0 ? lesson.best_xp : lesson.xp} XP
                        </span>
                        <span className="hidden sm:inline">{lesson.estimated_minutes} мин</span>
                      </div>
                    </button>
                  );
                })}

                {/* Module Capstone / Boss Row */}
                {mod.boss && (
                  <button
                    type="button"
                    onClick={() => onOpenBoss(mod, mod.boss)}
                    className="group flex w-full flex-wrap items-center justify-between gap-3 bg-[var(--bg-subtle)] px-5 py-3.5 text-left transition-colors duration-150 hover:bg-[var(--bg-hover)] cursor-pointer"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      {mod.boss.completed || mod.boss_completed ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-[var(--success-text)]" />
                      ) : (
                        <FolderGit2 className="h-4 w-4 shrink-0 text-[var(--accent)]" />
                      )}
                      <div className="min-w-0">
                        <div className="text-[0.9375rem] font-semibold text-[var(--text-primary)] group-hover:text-[var(--accent)]">
                          Проект модуля: {mod.boss.title}
                        </div>
                        <div className="truncate font-mono text-[0.8125rem] text-[var(--text-muted)]">
                          {mod.boss.workspace_dir}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-3 text-[0.8125rem] font-medium text-[var(--accent)] tabular-nums">
                      <span className="font-mono text-[var(--text-secondary)]">
                        +{mod.boss.xp_reward} XP
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <span>Проверить</span>
                        <ArrowRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </button>
                )}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
};
