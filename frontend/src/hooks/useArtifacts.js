/**
 * useArtifacts hook.
 *
 * Encapsulates all artifact-related state:
 *   • Server metadata (file sizes, artifact IDs, created_at)
 *   • Per-artifact download state (idle | downloading | done | error)
 *   • Individual download trigger
 *   • Preview content loading
 *   • Bulk download trigger
 */

import {
  useState,
  useEffect,
  useCallback,
  useRef,
} from 'react';
import {
  fetchArtifactList,
  downloadArtifactByType,
  fetchArtifactPreview,
  downloadAllArtifacts,
} from '../api/artifactApi';
import { ARTIFACT_DEFINITIONS } from '../utils/constants';

/**
 * @typedef {'idle'|'downloading'|'done'|'error'} DownloadState
 */

/**
 * @param {string | null} projectId
 * @returns {{
 *   artifacts: object[],
 *   isLoading: boolean,
 *   loadError: string|null,
 *   downloadStates: Record<string, DownloadState>,
 *   downloadBytes: Record<string, number>,
 *   downloadErrors: Record<string, string>,
 *   previewContent: string|null,
 *   previewKey: string|null,
 *   isPreviewLoading: boolean,
 *   isBulkDownloading: boolean,
 *   downloadOne: (key: string) => Promise<void>,
 *   openPreview: (key: string) => Promise<void>,
 *   closePreview: () => void,
 *   downloadAll: () => Promise<void>,
 *   retryFailed: () => void,
 *   totalDownloaded: number,
 * }}
 */
export function useArtifacts(projectId) {
  // ── Server metadata ──────────────────────────────────────────────
  const [artifacts, setArtifacts] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadError, setLoadError] = useState(null);

  // ── Per-artifact download state ──────────────────────────────────
  const [downloadStates, setDownloadStates] = useState(
    /** @type {Record<string, DownloadState>} */
    Object.fromEntries(ARTIFACT_DEFINITIONS.map((d) => [d.key, 'idle'])),
  );
  const [downloadBytes, setDownloadBytes]   = useState({});
  const [downloadErrors, setDownloadErrors] = useState({});

  // ── Preview state ────────────────────────────────────────────────
  const [previewContent, setPreviewContent]     = useState(null);
  const [previewKey, setPreviewKey]             = useState(null);
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);

  // ── Bulk download ────────────────────────────────────────────────
  const [isBulkDownloading, setIsBulkDownloading] = useState(false);

  // Prevent stale-closure issues in callbacks
  const projectIdRef = useRef(projectId);
  projectIdRef.current = projectId;

  // ── Load artifact metadata on mount / projectId change ──────────
  useEffect(() => {
    if (!projectId) return;

    let cancelled = false;
    setIsLoading(true);
    setLoadError(null);

    fetchArtifactList(projectId)
      .then((data) => {
        if (!cancelled) {
          setArtifacts(data);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setLoadError(err.message);
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => { cancelled = true; };
  }, [projectId]);

  // ── Helper: update one key in downloadStates ─────────────────────
  const setOneState = useCallback((key, state) => {
    setDownloadStates((prev) => ({ ...prev, [key]: state }));
  }, []);

  const setOneError = useCallback((key, msg) => {
    setDownloadErrors((prev) => ({ ...prev, [key]: msg }));
  }, []);

  const setOneBytes = useCallback((key, bytes) => {
    setDownloadBytes((prev) => ({ ...prev, [key]: bytes }));
  }, []);

  // ── Download a single artifact ───────────────────────────────────
  const downloadOne = useCallback(
    async (key) => {
      const pid = projectIdRef.current;
      if (!pid) return;

      const def = ARTIFACT_DEFINITIONS.find((d) => d.key === key);
      if (!def) return;

      setOneState(key, 'downloading');
      setOneError(key, '');

      try {
        const { bytes } = await downloadArtifactByType(pid, key, def.fileName);
        setOneState(key, 'done');
        setOneBytes(key, bytes);
      } catch (err) {
        setOneState(key, 'error');
        setOneError(key, err.message);
      }
    },
    [setOneState, setOneError, setOneBytes],
  );

  // ── Open inline preview ──────────────────────────────────────────
  const openPreview = useCallback(
    async (key) => {
      const pid = projectIdRef.current;
      if (!pid) return;

      setPreviewKey(key);
      setPreviewContent(null);
      setIsPreviewLoading(true);

      try {
        const text = await fetchArtifactPreview(pid, key);
        setPreviewContent(text);
      } catch (err) {
        setPreviewContent(`Error loading preview: ${err.message}`);
      } finally {
        setIsPreviewLoading(false);
      }
    },
    [],
  );

  const closePreview = useCallback(() => {
    setPreviewKey(null);
    setPreviewContent(null);
  }, []);

  // ── Bulk download all artifacts ──────────────────────────────────
  const downloadAll = useCallback(async () => {
    const pid = projectIdRef.current;
    if (!pid || isBulkDownloading) return;

    setIsBulkDownloading(true);

    await downloadAllArtifacts(
      pid,
      ARTIFACT_DEFINITIONS,
      (key, state) => {
        if (state === 'downloading') {
          setOneState(key, 'downloading');
          setOneError(key, '');
        } else if (state === 'done') {
          setOneState(key, 'done');
        } else {
          setOneState(key, 'error');
        }
      },
    );

    setIsBulkDownloading(false);
  }, [isBulkDownloading, setOneState, setOneError]);

  // ── Retry all failed downloads ───────────────────────────────────
  const retryFailed = useCallback(() => {
    Object.entries(downloadStates).forEach(([key, state]) => {
      if (state === 'error') {
        downloadOne(key);
      }
    });
  }, [downloadStates, downloadOne]);

  // ── Derived: count successful downloads ──────────────────────────
  const totalDownloaded = Object.values(downloadStates).filter(
    (s) => s === 'done',
  ).length;

  return {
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
  };
}