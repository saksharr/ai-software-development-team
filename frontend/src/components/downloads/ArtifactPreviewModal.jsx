import { useEffect, useRef } from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import ReactMarkdown from 'react-markdown';
import { ARTIFACT_DEFINITIONS } from '../../utils/constants';
import {
  estimateWordCount,
  estimateLineCount,
  formatBytes,
} from '../../utils/formatters';
import LoadingSpinner from '../common/LoadingSpinner';

/**
 * Full-screen modal for previewing an artifact's content.
 *
 * @param {{
 *   artifactKey: string | null,
 *   content: string | null,
 *   isLoading: boolean,
 *   onClose: () => void,
 *   onDownload: (key: string) => void,
 *   downloadState: string,
 * }} props
 */
export default function ArtifactPreviewModal({
  artifactKey,
  content,
  isLoading,
  onClose,
  onDownload,
  downloadState,
}) {
  const overlayRef = useRef(null);

  // Close on Escape
  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  // Prevent body scroll
  useEffect(() => {
    document.body.style.overflow = 'hidden';
    return () => { document.body.style.overflow = ''; };
  }, []);

  if (!artifactKey) return null;

  const def = ARTIFACT_DEFINITIONS.find((d) => d.key === artifactKey);
  if (!def) return null;

  const isMarkdown = def.extension === 'md';
  const wordCount  = content ? estimateWordCount(content)  : 0;
  const lineCount  = content ? estimateLineCount(content)  : 0;
  const byteSize   = content ? new Blob([content]).size    : 0;

  return (
    <div
      ref={overlayRef}
      onClick={(e) => { if (e.target === overlayRef.current) onClose(); }}
      className="fixed inset-0 z-50 flex items-center justify-center p-4
                 bg-black/60 backdrop-blur-sm animate-fade-in"
    >
      <div className="relative w-full max-w-5xl max-h-[90vh] flex flex-col
                      bg-white rounded-2xl shadow-2xl overflow-hidden animate-slide-up">

        {/* ── Modal header ─────────────────────────────────────── */}
        <div className={`px-6 py-4 border-b border-gray-200 ${def.bgLight} flex-shrink-0`}>
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="text-3xl">{def.icon}</span>
              <div>
                <h2 className={`text-lg font-bold ${def.textColor}`}>
                  {def.displayName}
                </h2>
                <p className="text-xs text-gray-500 mt-0.5 font-mono">
                  {def.fileName}
                </p>
              </div>
            </div>

            {/* Stats pills */}
            {content && (
              <div className="flex items-center gap-2 flex-wrap justify-end">
                <span className="text-xs bg-white border border-gray-200 text-gray-600 px-2 py-0.5 rounded-full">
                  {isMarkdown ? `${wordCount.toLocaleString()} words` : `${lineCount.toLocaleString()} lines`}
                </span>
                <span className="text-xs bg-white border border-gray-200 text-gray-600 px-2 py-0.5 rounded-full">
                  {formatBytes(byteSize)}
                </span>
              </div>
            )}

            <button
              onClick={onClose}
              className="flex-shrink-0 p-2 rounded-lg text-gray-400
                         hover:text-gray-600 hover:bg-white/70 transition-colors"
            >
              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        {/* ── Modal body ───────────────────────────────────────── */}
        <div className="flex-1 overflow-auto custom-scrollbar">
          {isLoading && (
            <div className="flex items-center justify-center py-20">
              <LoadingSpinner size="lg" label="Loading preview…" />
            </div>
          )}

          {!isLoading && !content && (
            <div className="flex items-center justify-center py-20 text-gray-400">
              <p>No content available for preview.</p>
            </div>
          )}

          {!isLoading && content && isMarkdown && (
            <div className="prose prose-sm max-w-none p-8">
              <ReactMarkdown>{content}</ReactMarkdown>
            </div>
          )}

          {!isLoading && content && !isMarkdown && (
            <SyntaxHighlighter
              style={oneDark}
              language={def.language}
              showLineNumbers
              wrapLongLines
              customStyle={{
                margin: 0,
                borderRadius: 0,
                fontSize: '0.8125rem',
                minHeight: '100%',
              }}
            >
              {content}
            </SyntaxHighlighter>
          )}
        </div>

        {/* ── Modal footer ─────────────────────────────────────── */}
        <div className="px-6 py-4 border-t border-gray-200 bg-gray-50 flex-shrink-0
                        flex items-center justify-between gap-4">
          <p className="text-xs text-gray-500">
            Generated by {def.agentLabel}
          </p>
          <div className="flex items-center gap-3">
            <button
              onClick={onClose}
              className="btn-secondary text-sm"
            >
              Close
            </button>
            <button
              onClick={() => onDownload(def.key)}
              disabled={downloadState === 'downloading'}
              className="btn-primary text-sm"
            >
              {downloadState === 'done' ? '✓ Downloaded' : '⬇ Download'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}