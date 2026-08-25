import { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useGeneration } from '../context/GenerationContext';

export default function ResultsPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const { reset } = useGeneration();
  const result   = location.state?.result;
  const [activeTab, setActiveTab] = useState('requirements');

  if (!result) {
    return (
      <div className="max-w-xl mx-auto text-center py-20">
        <span className="text-6xl block mb-6">🤷</span>
        <h2 className="text-xl font-semibold text-gray-900">No Results Found</h2>
        <p className="text-gray-500 mt-2 mb-6">
          Generate a project first to see results here.
        </p>
        <button
          onClick={() => { reset(); navigate('/'); }}
          className="inline-flex items-center gap-2 px-6 py-3 rounded-lg
                     font-semibold text-white bg-brand-600 hover:bg-brand-700"
        >
          ← Go to Project Input
        </button>
      </div>
    );
  }

  // ── Extract data from result (matches runner._build_result shape) ──
  const requirementsDoc  = result.requirements_document || '';
  const architectureDoc  = result.architecture_document || '';
  const generatedFiles   = result.generated_files       || [];
  const testFiles        = result.test_files            || [];
  const docFiles         = result.documentation_files   || [];
  const bugs             = result.potential_bugs        || [];
  const artifacts        = result.artifacts             || {};
  const projectId        = result.generation_id         || result.project_id || '';

  const tabs = [
    { key: 'requirements', label: '📋 Requirements', count: requirementsDoc ? 1 : 0  },
    { key: 'architecture', label: '🏗️ Architecture',  count: architectureDoc ? 1 : 0  },
    { key: 'code',         label: '💻 Code',          count: generatedFiles.length    },
    { key: 'tests',        label: '🧪 Tests',         count: testFiles.length         },
    { key: 'docs',         label: '📖 Docs',          count: docFiles.length          },
    { key: 'downloads',    label: '📥 Downloads',     count: Object.keys(artifacts).length },
  ];

  return (
    <div className="space-y-6">

      {/* ── Header ── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">
            {result.project_name || 'Generated Project'}
          </h2>
          <p className="text-sm text-gray-500 mt-1 flex flex-wrap gap-3">
            <span>
              Status:{' '}
              <span className={`font-medium ${
                result.success ? 'text-green-600' : 'text-red-600'
              }`}>
                {result.pipeline_status || 'unknown'}
              </span>
            </span>
            {result.total_elapsed_seconds > 0 && (
              <span>⏱ {result.total_elapsed_seconds.toFixed(1)}s</span>
            )}
            {generatedFiles.length > 0 && (
              <span>📄 {generatedFiles.length} files</span>
            )}
            {testFiles.length > 0 && (
              <span>🧪 {testFiles.length} tests</span>
            )}
            {result.revision_iteration > 0 && (
              <span>🔄 {result.revision_iteration} revisions</span>
            )}
          </p>
        </div>
        <button
          onClick={() => { reset(); navigate('/'); }}
          className="px-4 py-2 rounded-lg text-sm font-medium text-gray-700
                     bg-white border border-gray-300 hover:bg-gray-50 shrink-0"
        >
          ✨ New Project
        </button>
      </div>

      {/* ── Tabs ── */}
      <div className="flex flex-wrap gap-2">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`px-4 py-2 text-sm font-medium rounded-lg transition-all flex items-center gap-1.5 ${
              activeTab === tab.key
                ? 'bg-brand-600 text-white'
                : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100 border border-gray-200'
            }`}
          >
            {tab.label}
            {tab.count > 0 && (
              <span className={`text-xs px-1.5 py-0.5 rounded-full font-mono ${
                activeTab === tab.key
                  ? 'bg-white/20 text-white'
                  : 'bg-gray-200 text-gray-600'
              }`}>
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* ── Tab Content ── */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">

        {/* Requirements */}
        {activeTab === 'requirements' && (
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              📋 Requirements Document
            </h3>
            {requirementsDoc ? (
              <pre className="whitespace-pre-wrap text-sm text-gray-700
                              bg-gray-50 rounded-lg p-4 max-h-[600px] overflow-auto
                              font-sans leading-relaxed">
                {requirementsDoc}
              </pre>
            ) : (
              <EmptyState message="No requirements document generated." />
            )}
          </div>
        )}

        {/* Architecture */}
        {activeTab === 'architecture' && (
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              🏗️ Architecture Specification
            </h3>
            {architectureDoc ? (
              <pre className="whitespace-pre-wrap text-sm text-gray-700
                              bg-gray-50 rounded-lg p-4 max-h-[600px] overflow-auto
                              font-sans leading-relaxed">
                {architectureDoc}
              </pre>
            ) : (
              <EmptyState message="No architecture document generated." />
            )}
          </div>
        )}

        {/* Code */}
        {activeTab === 'code' && (
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              💻 Generated Source Code
              {generatedFiles.length > 0 && (
                <span className="ml-2 text-sm font-normal text-gray-500">
                  ({generatedFiles.length} files)
                </span>
              )}
            </h3>
            {generatedFiles.length > 0 ? (
              <CodeFileViewer files={generatedFiles} />
            ) : (
              <EmptyState message="No source code files generated." />
            )}
          </div>
        )}

        {/* Tests */}
        {activeTab === 'tests' && (
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              🧪 Test Suite
              {testFiles.length > 0 && (
                <span className="ml-2 text-sm font-normal text-gray-500">
                  ({testFiles.length} files)
                </span>
              )}
            </h3>
            {testFiles.length > 0 ? (
              <CodeFileViewer files={testFiles} />
            ) : (
              <EmptyState message="No test files generated." />
            )}

            {/* Bug report */}
            {bugs.length > 0 && (
              <div className="mt-6">
                <h4 className="text-base font-semibold text-gray-900 mb-3">
                  🐛 Bug Reports ({bugs.length})
                </h4>
                <div className="space-y-2">
                  {bugs.map((bug, i) => (
                    <BugCard key={bug.id || i} bug={bug} />
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Documentation */}
        {activeTab === 'docs' && (
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              📖 Documentation
              {docFiles.length > 0 && (
                <span className="ml-2 text-sm font-normal text-gray-500">
                  ({docFiles.length} documents)
                </span>
              )}
            </h3>
            {docFiles.length > 0 ? (
              <DocViewer documents={docFiles} />
            ) : (
              <EmptyState message="No documentation generated." />
            )}
          </div>
        )}

        {/* Downloads */}
        {activeTab === 'downloads' && (
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              📥 Download Artifacts
            </h3>
            <DownloadLinks
              projectId={projectId}
              artifacts={artifacts}
              hasRequirements={!!requirementsDoc}
              hasArchitecture={!!architectureDoc}
              hasCode={generatedFiles.length > 0}
              hasTests={testFiles.length > 0}
              hasDocs={docFiles.length > 0}
            />
          </div>
        )}

      </div>
    </div>
  );
}

// ── Sub-components ────────────────────────────────────────────────────────────

function EmptyState({ message }) {
  return (
    <div className="text-center py-12 text-gray-400">
      <span className="text-4xl block mb-3">📭</span>
      <p className="text-sm">{message}</p>
    </div>
  );
}

function CodeFileViewer({ files }) {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const file = files[Math.min(selectedIdx, files.length - 1)];

  return (
    <div>
      {/* File selector tabs */}
      <div className="flex flex-wrap gap-1.5 mb-3 max-h-28 overflow-y-auto">
        {files.map((f, idx) => {
          const name = (f.file_path || f.file_name || `file_${idx}`)
            .split('/').pop();
          return (
            <button
              key={f.file_path || idx}
              onClick={() => setSelectedIdx(idx)}
              title={f.file_path || f.file_name || ''}
              className={`px-2.5 py-1 rounded text-xs font-mono transition-all shrink-0 ${
                idx === selectedIdx
                  ? 'bg-gray-900 text-green-400'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {name}
            </button>
          );
        })}
      </div>

      {/* File content */}
      {file && (
        <div>
          <div className="bg-gray-800 text-gray-300 text-xs font-mono px-4 py-2
                          rounded-t-lg flex justify-between items-center gap-4">
            <span className="truncate text-green-300">
              {file.file_path || file.file_name || 'unknown'}
            </span>
            {file.description && (
              <span className="text-gray-500 text-right shrink-0 max-w-xs truncate">
                {file.description}
              </span>
            )}
          </div>
          <pre className="bg-gray-900 text-green-400 text-xs font-mono p-4
                          rounded-b-lg max-h-[500px] overflow-auto leading-relaxed">
            {file.content || '# No content'}
          </pre>
        </div>
      )}
    </div>
  );
}

function DocViewer({ documents }) {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const doc = documents[Math.min(selectedIdx, documents.length - 1)];

  return (
    <div>
      <div className="flex flex-wrap gap-1.5 mb-3">
        {documents.map((d, idx) => (
          <button
            key={d.file_name || idx}
            onClick={() => setSelectedIdx(idx)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
              idx === selectedIdx
                ? 'bg-brand-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-brand-50'
            }`}
          >
            {d.file_name || d.document_type || `doc_${idx}`}
          </button>
        ))}
      </div>
      {doc && (
        <pre className="whitespace-pre-wrap text-sm text-gray-700
                        bg-gray-50 rounded-lg p-4 max-h-[500px] overflow-auto
                        font-sans leading-relaxed">
          {doc.content || 'No content'}
        </pre>
      )}
    </div>
  );
}

function BugCard({ bug }) {
  const severityStyles = {
    critical: 'bg-red-50 border-red-200',
    high:     'bg-orange-50 border-orange-200',
    medium:   'bg-amber-50 border-amber-200',
    low:      'bg-gray-50 border-gray-200',
  };
  const badgeStyles = {
    critical: 'bg-red-200 text-red-800',
    high:     'bg-orange-200 text-orange-800',
    medium:   'bg-amber-200 text-amber-800',
    low:      'bg-gray-200 text-gray-700',
  };
  const sev = bug.severity || 'low';

  return (
    <div className={`p-3 rounded-lg border text-sm ${severityStyles[sev] || severityStyles.low}`}>
      <div className="flex items-center gap-2 mb-1 flex-wrap">
        <span className={`px-2 py-0.5 rounded text-xs font-bold uppercase ${badgeStyles[sev] || badgeStyles.low}`}>
          {sev}
        </span>
        {bug.id && (
          <span className="text-xs font-mono text-gray-500">{bug.id}</span>
        )}
        {bug.file && (
          <span className="font-mono text-xs text-gray-500 truncate">{bug.file}</span>
        )}
      </div>
      <p className="text-gray-700">{bug.description}</p>
      {bug.suggestion && (
        <p className="text-gray-500 mt-1 text-xs">💡 {bug.suggestion}</p>
      )}
    </div>
  );
}

function DownloadLinks({ projectId, artifacts, hasRequirements, hasArchitecture, hasCode, hasTests, hasDocs }) {
  const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';
  const [loading,  setLoading]  = useState({});
  const [errors,   setErrors]   = useState({});

  const defs = [
    { key: 'requirements', file: 'requirements.md',      icon: '📋', label: 'Requirements',  available: hasRequirements },
    { key: 'architecture', file: 'architecture.md',      icon: '🏗️', label: 'Architecture',   available: hasArchitecture },
    { key: 'code',         file: 'generated_code.json',  icon: '💻', label: 'Source Code',    available: hasCode        },
    { key: 'tests',        file: 'test_suite.json',      icon: '🧪', label: 'Test Suite',     available: hasTests       },
    { key: 'readme',       file: 'documentation.json',   icon: '📖', label: 'Documentation',  available: hasDocs        },
  ];

  // Also mark available if the artifact exists in the DB artifacts map
  const effectiveDefs = defs.map((d) => ({
    ...d,
    available: d.available || !!artifacts[d.key],
  }));

  const handleDownload = async (artifactKey, fileName) => {
    if (!projectId) {
      alert('No project ID available for download.');
      return;
    }

    setLoading((prev) => ({ ...prev, [artifactKey]: true }));
    setErrors((prev) => ({ ...prev, [artifactKey]: null }));

    try {
      const url = `${API_BASE}/artifacts/${encodeURIComponent(projectId)}/${artifactKey}`;
      const response = await fetch(url, {
        method:      'GET',
        credentials: 'same-origin',
        headers:     { Accept: '*/*' },
      });

      if (!response.ok) {
        // Try to extract a human-readable error message
        const contentType = response.headers.get('content-type') || '';
        let errMsg = `Download failed (${response.status} ${response.statusText})`;
        if (contentType.includes('application/json')) {
          const body = await response.json().catch(() => ({}));
          errMsg = body.detail || body.message || errMsg;
        }
        throw new Error(errMsg);
      }

      const blob      = await response.blob();

      // Use Content-Disposition filename if the server sends one
      const cd       = response.headers.get('content-disposition') || '';
      const cdMatch  = cd.match(/filename="([^"]+)"/);
      const saveName = cdMatch ? cdMatch[1] : fileName;

      const objectUrl = URL.createObjectURL(blob);
      const a         = document.createElement('a');
      a.href          = objectUrl;
      a.download      = saveName;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(objectUrl), 5_000);
    } catch (err) {
      console.error('Download error:', err);
      setErrors((prev) => ({ ...prev, [artifactKey]: err.message }));
    } finally {
      setLoading((prev) => ({ ...prev, [artifactKey]: false }));
    }
  };

  const handleDownloadAll = async () => {
    if (!projectId) return;
    setLoading((prev) => ({ ...prev, _all: true }));
    setErrors((prev)  => ({ ...prev, _all: null }));
    try {
      const url = `${API_BASE}/artifacts/${encodeURIComponent(projectId)}/download-all`;
      const response = await fetch(url, { credentials: 'same-origin' });
      if (!response.ok) throw new Error(`ZIP download failed (${response.status})`);
      const blob      = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const a         = document.createElement('a');
      a.href          = objectUrl;
      a.download      = `${projectId}_artifacts.zip`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(objectUrl), 5_000);
    } catch (err) {
      setErrors((prev) => ({ ...prev, _all: err.message }));
    } finally {
      setLoading((prev) => ({ ...prev, _all: false }));
    }
  };

  const anyAvailable = effectiveDefs.some((d) => d.available);

  return (
    <div>
      {!projectId && (
        <div className="mb-4 p-3 rounded-lg bg-amber-50 border border-amber-200 text-sm text-amber-700">
          ⚠️ Project ID not available — downloads may not work.
        </div>
      )}

      {/* Download All button */}
      {anyAvailable && (
        <div className="mb-4">
          <button
            onClick={handleDownloadAll}
            disabled={loading._all}
            className="w-full py-2.5 rounded-lg text-sm font-semibold transition-all
                       bg-gray-900 text-white hover:bg-gray-700 disabled:opacity-50
                       flex items-center justify-center gap-2"
          >
            {loading._all ? '⏳ Preparing ZIP…' : '📦 Download All as ZIP'}
          </button>
          {errors._all && (
            <p className="mt-1 text-xs text-red-600">⚠ {errors._all}</p>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {effectiveDefs.map((art) => (
          <div
            key={art.key}
            className={`rounded-xl border p-4 transition-all ${
              art.available
                ? 'border-gray-200 bg-white hover:shadow-md hover:border-brand-300'
                : 'border-gray-100 bg-gray-50 opacity-50'
            }`}
          >
            <div className="flex items-center gap-3 mb-3">
              <span className="text-2xl">{art.icon}</span>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">{art.label}</h4>
                <p className="text-xs text-gray-500 font-mono">{art.file}</p>
              </div>
            </div>

            <button
              onClick={() => art.available && handleDownload(art.key, art.file)}
              disabled={!art.available || loading[art.key]}
              className={`w-full py-2 rounded-lg text-sm font-medium transition-all ${
                art.available && !loading[art.key]
                  ? 'bg-brand-600 text-white hover:bg-brand-700 cursor-pointer'
                  : 'bg-gray-200 text-gray-400 cursor-not-allowed'
              }`}
            >
              {loading[art.key]
                ? '⏳ Downloading…'
                : art.available
                ? '⬇ Download'
                : 'Not Generated'}
            </button>

            {errors[art.key] && (
              <p className="mt-1.5 text-xs text-red-600 leading-snug">
                ⚠ {errors[art.key]}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}