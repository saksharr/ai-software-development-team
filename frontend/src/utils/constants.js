/**
 * App-wide constants.
 */

// API base — uses Vite proxy in dev, real URL in production
export const API_BASE =
  import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const WS_BASE =
  import.meta.env.VITE_WS_URL ||
  `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}`;

export const ARTIFACT_TYPES = [
  { key: 'requirements', label: 'Requirements',  icon: '📋', file: 'requirements.md'   },
  { key: 'architecture', label: 'Architecture',  icon: '🏗️', file: 'architecture.md'   },
  { key: 'code',         label: 'Source Code',   icon: '💻', file: 'generated_code.json'},
  { key: 'tests',        label: 'Test Suite',    icon: '🧪', file: 'test_suite.json'    },
  { key: 'readme',       label: 'Documentation', icon: '📖', file: 'documentation.json' },
];

export const AGENT_LABELS = {
  requirements: { label: 'Business Analyst',   icon: '📋', color: 'blue'   },
  architect:    { label: 'Software Architect',  icon: '🏗️', color: 'purple' },
  developer:    { label: 'Developer',           icon: '💻', color: 'green'  },
  tester:       { label: 'QA Tester',           icon: '🧪', color: 'orange' },
  docs:         { label: 'Technical Writer',    icon: '📖', color: 'rose'   },
};

export const ALL_AGENTS = ['requirements', 'architect', 'developer', 'tester', 'docs'];