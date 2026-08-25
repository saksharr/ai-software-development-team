import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { AGENT_META } from '../../utils/constants';

/**
 * @param {{ data: { documents: Array, document_count: number } }} props
 */
export default function DocumentationPanel({ data }) {
  const [activeDoc, setActiveDoc] = useState(0);

  if (!data || !data.documents || data.documents.length === 0) return null;
  const meta = AGENT_META.documentation;
  const doc = data.documents[activeDoc];

  return (
    <div className={`card border ${meta.borderColor} animate-slide-up`}>
      {/* Header with doc tabs */}
      <div className={`p-5 ${meta.bgColor} border-b ${meta.borderColor}`}>
        <div className="flex items-center gap-3 mb-3">
          <span className="text-2xl">{meta.icon}</span>
          <h3 className="text-base font-semibold text-gray-900">
            {meta.label}
          </h3>
          <span className="text-xs bg-rose-100 text-rose-700 px-2 py-0.5 rounded-full">
            {data.document_count} document(s)
          </span>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {data.documents.map((d, idx) => (
            <button
              key={d.file_name}
              onClick={() => setActiveDoc(idx)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                idx === activeDoc
                  ? 'bg-rose-700 text-white'
                  : 'bg-white text-gray-600 hover:bg-rose-100 border border-gray-200'
              }`}
            >
              {d.file_name}
            </button>
          ))}
        </div>
      </div>

      {/* Active document content */}
      {doc && (
        <div className="prose prose-sm max-w-none p-6 max-h-[600px] overflow-auto custom-scrollbar">
          <ReactMarkdown>{doc.content}</ReactMarkdown>
        </div>
      )}
    </div>
  );
}