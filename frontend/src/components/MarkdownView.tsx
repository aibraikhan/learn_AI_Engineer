import React from 'react';

interface MarkdownViewProps {
  content: string;
  className?: string;
}

function renderInline(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  const regex = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)]+\))/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let keyIdx = 0;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith('`') && token.endsWith('`')) {
      parts.push(
        <code
          key={keyIdx++}
          className="rounded bg-[var(--bg-code)] px-1.5 py-0.5 font-mono text-[0.85em] text-[var(--text-primary)] border border-[var(--border-subtle)]"
        >
          {token.slice(1, -1)}
        </code>,
      );
    } else if (token.startsWith('**') && token.endsWith('**')) {
      parts.push(
        <strong key={keyIdx++} className="font-semibold text-[var(--text-primary)]">
          {token.slice(2, -2)}
        </strong>,
      );
    } else if (token.startsWith('*') && token.endsWith('*')) {
      parts.push(
        <em key={keyIdx++} className="italic text-[var(--text-secondary)]">
          {token.slice(1, -1)}
        </em>,
      );
    } else if (token.startsWith('[')) {
      const m = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(token);
      if (m) {
        parts.push(
          <a
            key={keyIdx++}
            href={m[2]}
            target="_blank"
            rel="noreferrer"
            className="text-[var(--accent)] underline underline-offset-2 hover:opacity-80"
          >
            {m[1]}
          </a>,
        );
      } else {
        parts.push(token);
      }
    }
    lastIndex = regex.lastIndex;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }

  return parts;
}

export const MarkdownView: React.FC<MarkdownViewProps> = ({ content, className = '' }) => {
  if (!content) return null;

  const lines = content.replace(/\r\n/g, '\n').split('\n');
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let blockKey = 0;

  while (i < lines.length) {
    const line = lines[i];

    if (line.trim().startsWith('```')) {
      const lang = line.trim().slice(3).trim();
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i++;
      }
      i++;
      blocks.push(
        <div
          key={blockKey++}
          className="my-3 overflow-hidden rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-code)]"
        >
          {lang && (
            <div className="border-b border-[var(--border-subtle)] px-3 py-1 text-[0.8125rem] font-mono text-[var(--text-muted)]">
              {lang}
            </div>
          )}
          <pre className="overflow-x-auto p-3.5 text-[0.8125rem] leading-relaxed font-mono text-[var(--text-primary)]">
            <code>{codeLines.join('\n')}</code>
          </pre>
        </div>,
      );
      continue;
    }

    if (!line.trim()) {
      i++;
      continue;
    }

    const headingMatch = /^(#{1,4})\s+(.+)$/.exec(line.trim());
    if (headingMatch) {
      const level = headingMatch[1].length;
      const text = headingMatch[2];
      const cls =
        level === 1
          ? 'mt-5 mb-2 text-[1.125rem] font-semibold text-[var(--text-primary)] tracking-[-0.015em]'
          : level === 2
            ? 'mt-4 mb-1.5 text-[1.125rem] font-semibold text-[var(--text-primary)] tracking-[-0.015em]'
            : 'mt-3.5 mb-1 text-[0.9375rem] font-semibold text-[var(--text-primary)]';
      blocks.push(
        <div key={blockKey++} className={cls}>
          {renderInline(text)}
        </div>,
      );
      i++;
      continue;
    }

    if (line.trim().startsWith('>')) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ''));
        i++;
      }
      blocks.push(
        <blockquote
          key={blockKey++}
          className="my-3 max-w-[65ch] border-l-2 border-[var(--accent)] bg-[var(--bg-subtle)] px-3.5 py-2.5 text-[0.9375rem] leading-relaxed text-[var(--text-secondary)] rounded-r"
        >
          {quoteLines.map((ql, idx) => (
            <p key={idx} className={idx > 0 ? 'mt-1.5' : ''}>
              {renderInline(ql)}
            </p>
          ))}
        </blockquote>,
      );
      continue;
    }

    if (/^\s*[-*]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*]\s+/, ''));
        i++;
      }
      blocks.push(
        <ul
          key={blockKey++}
          className="my-2.5 max-w-[65ch] space-y-1.5 pl-5 text-[0.9375rem] text-[var(--text-secondary)] list-disc marker:text-[var(--text-muted)]"
        >
          {items.map((item, idx) => (
            <li key={idx} className="leading-relaxed">
              {renderInline(item)}
            </li>
          ))}
        </ul>,
      );
      continue;
    }

    if (/^\s*\d+\.\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ''));
        i++;
      }
      blocks.push(
        <ol
          key={blockKey++}
          className="my-2.5 max-w-[65ch] space-y-1.5 pl-5 text-[0.9375rem] text-[var(--text-secondary)] list-decimal marker:text-[var(--text-muted)]"
        >
          {items.map((item, idx) => (
            <li key={idx} className="leading-relaxed">
              {renderInline(item)}
            </li>
          ))}
        </ol>,
      );
      continue;
    }

    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !lines[i].trim().startsWith('```') &&
      !lines[i].trim().startsWith('#') &&
      !lines[i].trim().startsWith('>') &&
      !/^\s*[-*]\s+/.test(lines[i]) &&
      !/^\s*\d+\.\s+/.test(lines[i])
    ) {
      paraLines.push(lines[i].trim());
      i++;
    }
    blocks.push(
      <p key={blockKey++} className="my-2.5 max-w-[65ch] text-[0.9375rem] leading-relaxed text-[var(--text-secondary)]">
        {renderInline(paraLines.join(' '))}
      </p>,
    );
  }

  return <div className={`space-y-1 ${className}`}>{blocks}</div>;
};
