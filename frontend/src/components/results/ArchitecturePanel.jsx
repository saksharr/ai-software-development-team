import AgentSection from './AgentSection';
import { AGENT_META } from '../../utils/constants';

/**
 * @param {{ data: { document: string, open_questions?: string[] } }} props
 */
export default function ArchitecturePanel({ data }) {
  if (!data) return null;
  const meta = AGENT_META.architecture;

  return (
    <AgentSection
      title={meta.label}
      icon={meta.icon}
      content={data.document}
      language="markdown"
      bgClass={meta.bgColor}
      borderClass={meta.borderColor}
    />
  );
}