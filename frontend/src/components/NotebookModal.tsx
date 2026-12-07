import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowUpRight,
  CheckCircle2,
  Circle,
  Loader2,
  Search,
} from 'lucide-react';
import { api } from '../api/client';
import type { NotebookVaultEntry } from '../types/api';
import { ModalDialog } from './ModalDialog';

interface NotebookModalProps {
  onClose: () => void;
  onOpenLesson: (lessonId: string) => void;
}

function moduleOrderValue(code: string): number {
  const match = /^M(\d+)$/i.exec(code.trim());
  return match ? Number.parseInt(match[1], 10) : Number.MAX_SAFE_INTEGER;
}

export const NotebookModal: React.FC<NotebookModalProps> = ({ onClose, onOpenLesson }) => {
  const [entries, setEntries] = useState<NotebookVaultEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [moduleFilter, setModuleFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState<'all' | 'done' | 'todo'>('all');

  const availableModules = useMemo(() => {
    const codes = Array.from(
      new Set(entries.map((e) => e.module_code).filter(Boolean)),
    ).sort((a, b) => {
      const diff = moduleOrderValue(a) - moduleOrderValue(b);
      return diff !== 0 ? diff : a.localeCompare(b);
    });
    return ['ALL', ...codes];
  }, [entries]);

  useEffect(() => {
    let active = true;
    api
      .getNotebook()
      .then((res) => {
        if (active) setEntries(res.entries ?? []);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : 'Не удалось загрузить тетрадь');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return entries.filter((e) => {
      if (moduleFilter !== 'ALL' && e.module_code !== moduleFilter) return false;
      if (statusFilter === 'done' && !e.completed) return false;
      if (statusFilter === 'todo' && e.completed) return false;
      if (!q) return true;
      return (
        e.note_number.toLowerCase().includes(q) ||
        e.title.toLowerCase().includes(q) ||
        e.lesson_title.toLowerCase().includes(q) ||
        e.personal_summary.toLowerCase().includes(q) ||
        e.what_to_draw.toLowerCase().includes(q) ||
        e.notebook_page.toLowerCase().includes(q)
      );
    });
  }, [entries, moduleFilter, statusFilter, search]);

  const completedCount = entries.filter((e) => e.completed).length;

  return (
    <ModalDialog
      title={`Оглавление бумажной тетради (${completedCount}/${entries.length})`}
      subtitle="Индекс ваших рукописных схем со страницами и короткими заметками"
      maxWidthClass="max-w-5xl"
      onClose={onClose}
    >
      <div className="space-y-4">
        {/* Filters Bar */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-muted)]" />
            <input
              type="search"
              aria-label="Поиск по записям тетради"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Поиск по коду (M1-02), теме, странице или заметке..."
              className="w-full rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] py-2 pl-9 pr-3 text-[0.8125rem] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
            />
          </div>

          <select
            aria-label="Фильтр по модулю"
            value={moduleFilter}
            onChange={(e) => setModuleFilter(e.target.value)}
            className="rounded-lg border border-[var(--border-control)] bg-[var(--bg-surface)] px-3 py-2 text-[0.8125rem] text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none cursor-pointer"
          >
            {availableModules.map((m) => (
              <option key={m} value={m}>
                {m === 'ALL' ? 'Все модули' : m}
              </option>
            ))}
          </select>

          <div className="inline-flex items-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-0.5 text-[0.8125rem]">
            {(
              [
                { id: 'all', label: 'Все' },
                { id: 'done', label: 'Записано' },
                { id: 'todo', label: 'Осталось' },
              ] as const
            ).map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => setStatusFilter(s.id)}
                className={`rounded-md px-3 py-1 transition-colors duration-150 cursor-pointer ${
                  statusFilter === s.id
                    ? 'bg-[var(--bg-surface)] font-medium text-[var(--text-primary)] shadow-xs'
                    : 'text-[var(--text-muted)] hover:text-[var(--text-primary)]'
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>
        </div>

        {/* Table Content */}
        {loading ? (
          <div className="flex items-center justify-center py-14 gap-2 text-[0.9375rem] text-[var(--text-muted)]">
            <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
            <span>Загружаю записи тетради...</span>
          </div>
        ) : error ? (
          <div className="rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] p-4 text-[0.8125rem] text-[var(--danger-text)]">
            {error}
          </div>
        ) : filtered.length === 0 ? (
          <div className="py-12 text-center text-[0.9375rem] text-[var(--text-muted)]">
            Ничего не найдено по текущим фильтрам.
          </div>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-[var(--border-subtle)]">
            <table className="w-full text-left text-[0.8125rem]">
              <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <tr>
                  <th scope="col" className="px-3.5 py-2.5 font-semibold">Код</th>
                  <th scope="col" className="px-3.5 py-2.5 font-semibold">Статус</th>
                  <th scope="col" className="px-3.5 py-2.5 font-semibold">Стр.</th>
                  <th scope="col" className="px-3.5 py-2.5 font-semibold">Тема и схема</th>
                  <th scope="col" className="px-3.5 py-2.5 font-semibold">Ваша заметка</th>
                  <th scope="col" className="px-3.5 py-2.5 text-right font-semibold">Урок</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-surface)]">
                {filtered.map((entry) => (
                  <tr key={entry.lesson_id} className="hover:bg-[var(--bg-subtle)] transition-colors duration-150">
                    <td className="px-3.5 py-3 font-mono font-semibold text-[var(--text-primary)] whitespace-nowrap">
                      {entry.note_number}
                    </td>
                    <td className="px-3.5 py-3 whitespace-nowrap">
                      {entry.completed ? (
                        <span className="inline-flex items-center gap-1.5 text-[var(--success-text)] font-medium">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          <span>Записано</span>
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1.5 text-[var(--text-muted)]">
                          <Circle className="h-3.5 w-3.5" />
                          <span>Ожидает</span>
                        </span>
                      )}
                    </td>
                    <td className="px-3.5 py-3 font-mono text-[var(--text-secondary)] whitespace-nowrap tabular-nums">
                      {entry.notebook_page ? `стр. ${entry.notebook_page}` : '—'}
                    </td>
                    <td className="px-3.5 py-3 max-w-sm">
                      <div className="font-medium text-[var(--text-primary)]">{entry.title}</div>
                      <div className="mt-0.5 text-[var(--text-muted)] line-clamp-2">
                        {entry.what_to_draw}
                      </div>
                    </td>
                    <td className="px-3.5 py-3 max-w-xs text-[var(--text-secondary)]">
                      {entry.personal_summary ? (
                        <span className="line-clamp-2">{entry.personal_summary}</span>
                      ) : (
                        <span className="text-[var(--text-muted)]">Пока пусто</span>
                      )}
                    </td>
                    <td className="px-3.5 py-3 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => {
                          onClose();
                          onOpenLesson(entry.lesson_id);
                        }}
                        className="inline-flex items-center gap-1 font-medium text-[var(--accent)] hover:underline cursor-pointer"
                      >
                        <span>Открыть</span>
                        <ArrowUpRight className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </ModalDialog>
  );
};
