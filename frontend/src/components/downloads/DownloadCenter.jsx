import { useArtifacts } from '../../hooks/useArtifacts';
import { ARTIFACT_DEFINITIONS } from '../../utils/constants';
import DownloadCard from './DownloadCard';
import BulkDownloadBar from './BulkDownloadBar';
import DownloadStats from './DownloadStats';
import ArtifactPreviewModal from './ArtifactPreviewModal';
import LoadingSpinner from '../common/LoadingSpinner';
import ErrorAlert from '../common/ErrorAlert';

/**
 * Download Center — main orchestrator component.
 *
 * Renders:
 *   • DownloadStats row
 *   • BulkDownloadBar
 *   • Grid of DownloadCard (one per artifact)
 *   • ArtifactPreviewModal (conditional)
 *
 * @param {{ projectId: string }} props
 */
export default function DownloadCenter({ projectId }) {
  const {
    artifacts,
    isLoading,
    loadError,
    downloadStates,
    downloadBytes,
    downloadErrors,
    previewContent,
    previewKey,
    isPreviewLoading,
    isBulkDownloading,
    downloadOne,
    openPreview,
    closePreview,
    downloadAll,
    retryFailed,
    totalDownloaded,
  } = useArtifacts(projectId);

  const hasErrors = Object.values(downloadStates).some((s) => s === 'error');

  return (
    <section className="space-y-6 animate-fade-in">
      {/* ── Section heading ──────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            📥 Download Center
          </h2>
          <p className="text-sm text-gray-500 mt-1">
            Download all generated project artifacts to your machine.
          </p>
        </div>
      </div>

      {/* ── Loading state ─────────────────────────────────────── */}
      {isLoading && (
        <div className="flex justify-center py-12">
          <LoadingSpinner size="lg" label="Loading artifact metadata…" />
        </div>
      )}

      {/* ── Error loading metadata ────────────────────────────── */}
      {loadError && !isLoading && (
        <ErrorAlert
          message={`Could not load artifact list: ${loadError}`}
        />
      )}

      {/* ── Main content ─────────────────────────────────────── */}
      {!isLoading && (
        <>
          {/* Stats row */}
          <DownloadStats
            artifacts={artifacts}
            totalDownloaded={totalDownloaded}
            downloadBytes={downloadBytes}
          />

          {/* Bulk download bar */}
          <BulkDownloadBar
            totalDownloaded={totalDownloaded}
            total={ARTIFACT_DEFINITIONS.length}
            isBulkDownloading={isBulkDownloading}
            hasErrors={hasErrors}
            onDownloadAll={downloadAll}
            onRetryFailed={retryFailed}
          />

          {/* Card grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
            {ARTIFACT_DEFINITIONS.map((def) => {
              const serverData = artifacts.find(
                (a) => a.artifact_type === def.key,
              );
              return (
                <DownloadCard
                  key={def.key}
                  artifactKey={def.key}
                  serverData={serverData || null}
                  downloadState={downloadStates[def.key]}
                  downloadBytes={downloadBytes[def.key] || 0}
                  downloadError={downloadErrors[def.key] || ''}
                  onDownload={() => downloadOne(def.key)}
                  onPreview={() => openPreview(def.key)}
                />
              );
            })}
          </div>
        </>
      )}

      {/* ── Preview modal ─────────────────────────────────────── */}
      {previewKey && (
        <ArtifactPreviewModal
          artifactKey={previewKey}
          content={previewContent}
          isLoading={isPreviewLoading}
          onClose={closePreview}
          onDownload={downloadOne}
          downloadState={downloadStates[previewKey] || 'idle'}
        />
      )}
    </section>
  );
}