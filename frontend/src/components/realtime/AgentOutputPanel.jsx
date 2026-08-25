import { AGENT_STEPS, StepStatus } from '../../utils/constants';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

/**
 * Shows partial output for completed agents as they finish.
 * Renders Markdown for text agents, syntax-highlighted for code.
 *
 * @param {{
 *   agentOutputs: Record<string, string>,
 *   agentStatuses: Record<string, string>,
 * }} props
 */
export default function AgentOutputPanel({ agentOutputs, agentStatuses }) {
  const completedWithOutput = Object.entries(agentOutputs)
    .filter(([key, val]) => val && agentStatuses[key] === StepStatus.COMPLETED);

  if (completedWithOutput.length === 0) return null;

  return (
    <div className="space-y-4 animate-fade-in">
      <h3 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
        📄 Agent Outputs (as they arrive)
      </h3>

      {completedWithOutput.map(([key, preview]) => {
        const step      = AGENT_STEPS[key];
        const isCode    = key === 'code' || key === 'tests';

        return (
          <div key={key} className={`card border ${step?.borderColor ?? 'border-gray-200'} animate-slide-up`}>
            {/* Header */}
            <div className={`flex items-center gap-2.5 px-4 py-3 ${step?.bgColor ?? 'bg-gray-50'}`}>
              <span className="text-lg">{step?.icon}</span>
              <h4 className={`text-sm font-semibold ${step?.textColor ?? 'text-gray-700'}`}>
                {step?.label ?? key} — Output Preview
              </h4>
              <span className="ml-auto text-xs text-gray-400 bg-white px-2 py-0.5 rounded-full border">
                partial
              </span>
            </div>

            {/* Content */}
            {isCode ? (
              <div className="max-h-48 overflow-auto custom-scrollbar">
                <SyntaxHighlighter
                  style={oneDark}
                  language="python"
                  customStyle={{ margin: 0, fontSize: '0.75rem', borderRadius: 0 }}
                >
                  {preview}
                </SyntaxHighlighter>
              </div>
            ) : (
              <div className="px-4 py-3 prose prose-sm max-w-none max-h-48 overflow-auto custom-scrollbar">
                <ReactMarkdown>{preview}</ReactMarkdown>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}