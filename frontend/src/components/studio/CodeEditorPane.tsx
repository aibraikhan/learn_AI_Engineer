import React, { useEffect, useRef } from 'react';
import Editor, { type Monaco, type OnMount } from '@monaco-editor/react';
import { AlertTriangle, Loader2, Play, RotateCcw } from 'lucide-react';
import type { ResolvedColorScheme } from '../../hooks/useColorScheme';
import type { LessonType } from '../../types/api';

interface CodeEditorPaneProps {
  lessonType: LessonType;
  code: string;
  draftStatus: 'saved' | 'saving' | 'idle';
  hardcoreMode: boolean;
  running: boolean;
  cleanSlateRequired: boolean;
  resettingCleanSlate: boolean;
  resolvedScheme: ResolvedColorScheme;
  onChangeCode: (value: string) => void;
  onToggleHardcore: (checked: boolean) => void;
  onResetDraft: () => void;
  onResetCleanSlate: () => void;
  onRun: () => void;
}

export const CodeEditorPane: React.FC<CodeEditorPaneProps> = ({
  lessonType,
  code,
  draftStatus,
  hardcoreMode,
  running,
  cleanSlateRequired,
  resettingCleanSlate,
  resolvedScheme,
  onChangeCode,
  onToggleHardcore,
  onResetDraft,
  onResetCleanSlate,
  onRun,
}) => {
  const monacoRef = useRef<Monaco | null>(null);
  const onRunRef = useRef(onRun);
  onRunRef.current = onRun;

  const monacoThemeName = resolvedScheme === 'dark' ? 'forge-calm-dark' : 'forge-calm-light';

  useEffect(() => {
    if (monacoRef.current) {
      monacoRef.current.editor.setTheme(monacoThemeName);
    }
  }, [monacoThemeName]);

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
      onRunRef.current();
    });
  };

  return (
    <>
      {cleanSlateRequired && (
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
            onClick={onResetCleanSlate}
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
            {lessonType === 'sql' ? 'query.sql' : 'solution.py'}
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
          <label
            title="Отключает даже базовые подсказки синтаксиса как на живом интервью"
            className="inline-flex items-center gap-2 text-[0.8125rem] text-[var(--text-secondary)] cursor-pointer select-none"
          >
            <input
              type="checkbox"
              checked={hardcoreMode}
              onChange={(e) => onToggleHardcore(e.target.checked)}
              className="h-4 w-4 rounded cursor-pointer"
            />
            <span>Режим собеседования</span>
          </label>

          <button
            type="button"
            onClick={onResetDraft}
            title="Сбросить код к стартовому шаблону"
            className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[0.8125rem] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Сброс</span>
          </button>

          <button
            type="button"
            disabled={running}
            onClick={onRun}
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
          language={lessonType === 'sql' ? 'sql' : 'python'}
          value={code}
          onChange={(val) => onChangeCode(val ?? '')}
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
    </>
  );
};
