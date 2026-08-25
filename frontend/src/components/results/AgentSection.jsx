import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

/**
 * Generic collapsible agent output section with Markdown / code rendering.
 *
 * @param {{
 *   title: string,
 *   icon: string,
 *   content: string,
 *   language: string,
 *   defaultOpen?: boolean,
 *   badge?: React.ReactNode,
 *   bgClass?: string,
 *   borderClass?: string,
 * }} props
 */
export default function AgentSection({
  title,
  icon,
  content,
  language = 'markdown',
  defaultOpen = false,
  badge,
  bgClass = 'bg-gray-50',
  borderClass = 'border-gray-200',
}) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  if (!content) return null;

  const isMarkdown = language === 'markdown';

  return (
    <div className={`card border ${borderClass} animate-slide-up`}>
      {/* Header */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={`w-full flex items-center justify-between p-5 ${bgClass} hover:brightness-95 transition-all`}
      >
        <div className="flex items-center gap-3">
          <span className="text-2xl">{icon}</span>
          <h3 className="text-base font-semibold text-gray-900">{title}</h3>
          {badge}
        </div>
        <span
          className={`text-gray-400 transition-transform duration-200 ${
            isOpen ? 'rotate-180' : ''
          }`}
        >
          ▾
        </span>
      </button>

      {/* Content */}
      {isOpen && (
        <div className="border-t border-gray-200">
          {isMarkdown ? (
            <div className="prose prose-sm max-w-none p-6">
              <ReactMarkdown
                components={{
                  code({ inline, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || '');
                    return !inline && match ? (
                      <SyntaxHighlighter
                        style={oneDark}
                        language={match[1]}
                        PreTag="div"
                        className="!rounded-lg !text-sm"
                        {...props}
                      >
                        {String(children).replace(/\n$/, '')}
                      </SyntaxHighlighter>
                    ) : (
                      <code className={`${className} bg-gray-100 px-1.5 py-0.5 rounded text-sm`} {...props}>
                        {children}
                      </code>
                    );
                  },
                }}
              >
                {content}
              </ReactMarkdown>
            </div>
          ) : (
            <div className="max-h-[600px] overflow-auto custom-scrollbar">
              <SyntaxHighlighter
                style={oneDark}
                language={language}
                showLineNumbers
                wrapLongLines
                customStyle={{
                  margin: 0,
                  borderRadius: 0,
                  fontSize: '0.8125rem',
                }}
              >
                {content}
              </SyntaxHighlighter>
            </div>
          )}
        </div>
      )}
    </div>
  );
}