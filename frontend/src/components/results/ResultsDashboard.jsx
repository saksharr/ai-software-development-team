import { useState } from 'react';
import { AGENT_KEYS, AGENT_META } from '../../utils/constants';
import StatusBadge from '../common/StatusBadge';
import MetricsBar from './MetricsBar';
import RevisionTimeline from './RevisionTimeline';
import ArtifactDownloads from './ArtifactDownloads';
import RequirementsPanel from './RequirementsPanel';
import ArchitecturePanel from './ArchitecturePanel';
import CodePanel from './CodePanel';
import TestsPanel from './TestsPanel';
import DocumentationPanel from './DocumentationPanel';

/**
 * Map an agent key to its panel component.
 */
const PANEL_MAP = {
  requirements: RequirementsPanel,
  architecture: ArchitecturePanel,
  code: CodePanel,
  tests: TestsPanel,
  documentation: DocumentationPanel,
};

/**
 * Map GenerateResponse fields to the data each panel expects.
 */
function getAgentData(result, key) {
  switch (key) {
    case 'requirements':
      return result.requirements;
    case 'architecture':
      return result.architecture;
    case 'code':
      return result.code;
    case 'tests':
      return result.tests;
    case 'documentation':
      return result.documentation;
    default:
      return null;
  }
}

/**
 * Full results dashboard displayed after pipeline completes.
 *
 * @param {{ result: object, onNewProject: () => void }} props
 */
export default function ResultsDashboard({ result, onNewProject }) {
  const [activeTab, setActiveTab] = useState('requirements');

  if (!result) return null;

  const PanelComponent = PANEL_MAP[activeTab];
  const panelData = getAgentData(result, activeTab);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* ── Header ──────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">
            {result.project_name}
          </h2>
          <p className="text-sm text-gray-500 mt-1">
            Generation ID:{' '}
            <code className="text-xs bg-gray-100 px-1.5 py-0.5 rounded">
              {result.generation_id}
            </code>
          </p>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge status={result.status} />
          <button onClick={onNewProject} className="btn-secondary text-sm">
            ✨ New Project
          </button>
        </div>
      </div>

      {/* ── Metrics bar ────────────────────────────────────────── */}
      <MetricsBar metrics={result.metrics} />

      {/* ── Agent tabs ─────────────────────────────────────────── */}
      <div className="flex flex-wrap gap-2">
        {AGENT_KEYS.map((key) => {
          const meta = AGENT_META[key];
          const hasData = !!getAgentData(result, key);
          return (
            <button
              key={key}
              onClick={() => setActiveTab(key)}
              disabled={!hasData}
              className={`agent-tab ${
                activeTab === key
                  ? 'agent-tab-active'
                  : hasData
                    ? 'agent-tab-inactive'
                    : 'opacity-40 cursor-not-allowed text-gray-400'
              }`}
            >
              <span className="mr-1.5">{meta.icon}</span>
              {meta.label}
            </button>
          );
        })}
      </div>

      {/* ── Active panel ───────────────────────────────────────── */}
      {PanelComponent && <PanelComponent data={panelData} />}

      {/* ── Revision timeline ──────────────────────────────────── */}
      <RevisionTimeline history={result.revision_history} />

      {/* ── Download artifacts ─────────────────────────────────── */}
      <ArtifactDownloads projectId={result.generation_id} />
    </div>
  );
}