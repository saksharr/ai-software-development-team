import AgentSection from './AgentSection';
import { AGENT_META } from '../../utils/constants';

/**
 * @param {{ data: { document: string, clarification_questions?: string[], elapsed_seconds?: number } }} props
 */
export default function RequirementsPanel({ data }) {
  if (!data) return null;
  const meta = AGENT_META.requirements;

  return (
    <AgentSection
      title={meta.label}
      icon={meta.icon}
      content={data.document}
      language="markdown"
      defaultOpen
      bgClass={meta.bgColor}
      borderClass={meta.borderColor}
      badge={
        data.clarification_questions?.length > 0 && (
          <span className="text-xs bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full">
            {data.clarification_questions.length} question(s)
          </span>
        )
      }
    />
  );
}