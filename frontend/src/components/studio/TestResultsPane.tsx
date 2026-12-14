import React from 'react';
import { AlertTriangle, Award, CheckCircle2, Loader2, Play, XCircle } from 'lucide-react';
import type { RunResult } from '../../types/api';

interface TestResultsPaneProps {
  running: boolean;
  runError: string | null;
  runResult: RunResult | null;
}

export const TestResultsPane: React.FC<TestResultsPaneProps> = ({
  running,
  runError,
  runResult,
}) => {
  return (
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
            Напишите решение в редакторе и нажмите{' '}
            <code className="font-mono text-[var(--text-primary)]">Запустить (⌘↵)</code>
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
  );
};
