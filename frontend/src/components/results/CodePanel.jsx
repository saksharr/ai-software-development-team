import { useState } from 'react';
import { AGENT_META } from '../../utils/constants';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

/**
 * @param {{ data: { files: Array, file_count: number, implementation_notes: string[] } }} props
 */
export default function CodePanel({ data }) {
  const [selectedIdx, setSelectedIdx] = useState(0);

  if (!data || !data.files || data.files.length === 0) return null;
  const meta = AGENT_META.code;
  const file = data.files[selectedIdx];

  return (
    <div className={`card border ${meta.borderColor} animate-slide-up`}>
      {/* Header */}
      <div className={`p-5 ${meta.bgColor} border-b ${meta.borderColor}`}>
        <div className="flex items-center gap-3 mb-3">
          <span className="text-2xl">{meta.icon}</span>
          <h3 className="text-base font-semibold text-gray-900">
            {meta.label}
          </h3>
          <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full">
            {data.file_count} file{data.file_count !== 1 ? 's' : ''}
          </span>
        </div>

        {/* File selector tabs */}
        <div className="flex flex-wrap gap-1.5 max-h-24 overflow-y-auto custom-scrollbar">
          {data.files.map((f, idx) => (
            <button
              key={f.file_path}
              onClick={() => setSelectedIdx(idx)}
              className={`px-2.5 py-1 rounded text-xs font-mono transition-all ${
                idx === selectedIdx
                  ? 'bg-green-700 text-white'
                  : 'bg-white text-gray-600 hover:bg-green-100 border border-gray-200'
              }`}
            >
              {f.file_path.split('/').pop()}
            </button>
          ))}
        </div>
      </div>

      {/* Selected file display */}
      {file && (
        <div>
          <div className="px-5 py-2 bg-gray-800 text-gray-300 text-xs font-mono flex justify-between">
            <span>{file.file_path}</span>
            <span className="text-gray-500">{file.description}</span>
          </div>
          <div className="max-h-[500px] overflow-auto custom-scrollbar">
            <SyntaxHighlighter
              style={oneDark}
              language="python"
              showLineNumbers
              customStyle={{ margin: 0, borderRadius: 0, fontSize: '0.8125rem' }}
            >
              {file.content}
            </SyntaxHighlighter>
          </div>
        </div>
      )}

      {/* Implementation notes */}
      {data.implementation_notes?.length > 0 && (
        <div className="p-4 border-t border-gray-200 bg-gray-50">
          <p className="text-xs font-semibold text-gray-500 mb-2">
            Implementation Notes
          </p>
          <ul className="space-y-1">
            {data.implementation_notes.map((note, i) => (
              <li key={i} className="text-xs text-gray-600 flex gap-2">
                <span className="text-gray-400">•</span>
                {note}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}