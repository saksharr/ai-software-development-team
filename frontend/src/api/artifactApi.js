/**
 * Artifact API — all calls related to downloading and listing artifacts.
 *
 * The five canonical artifact endpoints on the FastAPI backend are:
 *
 *   GET /api/v1/artifacts/{project_id}               – list metadata
 *   GET /api/v1/artifacts/{project_id}/{type}         – download by type
 *   GET /api/v1/artifacts/id/{artifact_id}            – download by UUID
 *   GET /api/v1/artifacts/id/{artifact_id}/preview    – inline preview
 *
 * This module provides:
 *   • fetchArtifactList()       – metadata for all 5 artifacts
 *   • downloadArtifactByType()  – triggers browser download
 *   • fetchArtifactPreview()    – returns file content as text
 *   • buildDownloadUrl()        – returns a URL string for <a href>
 *   • downloadAllAsZip()        – fetches all files and zips client-side
 */

import { API_BASE } from '../utils/constants';

// ─────────────────────────────────────────────────────────────────────
// Fetch helpers
// ─────────────────────────────────────────────────────────────────────

/**
 * Return request headers including the API key if stored.
 * @returns {HeadersInit}
 */
function buildHeaders() {
  const headers = {};
  const apiKey = localStorage.getItem('apiKey');
  if (apiKey) headers['X-API-Key'] = apiKey;
  return headers;
}

/**
 * Fetch artifact list metadata for a project.
 *
 * @param {string} projectId
 * @returns {Promise<import('../utils/constants').ArtifactDefinition[]>}
 */
export async function fetchArtifactList(projectId) {
  const res = await fetch(
    `${API_BASE}/artifacts/${encodeURIComponent(projectId)}`,
    { headers: buildHeaders() },
  );

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.message || `Failed to load artifacts (${res.status})`);
  }

  const json = await res.json();
  // Backend wraps in { success, data: { artifacts: [...] } }
  return json.data?.artifacts ?? [];
}

/**
 * Build a direct download URL for a canonical artifact type.
 *
 * @param {string} projectId
 * @param {string} artifactType  – one of ARTIFACT_KEYS
 * @returns {string}
 */
export function buildDownloadUrl(projectId, artifactType) {
  return `${API_BASE}/artifacts/${encodeURIComponent(projectId)}/${artifactType}`;
}

/**
 * Programmatically trigger a browser download for an artifact.
 *
 * Uses a hidden <a> element so the browser receives the correct
 * Content-Disposition header from the server and saves the file
 * with the right name.
 *
 * @param {string} projectId
 * @param {string} artifactType  – e.g. 'code', 'tests', 'readme'
 * @param {string} fileName      – suggested save-as filename
 * @returns {Promise<{ bytes: number }>}
 */
export async function downloadArtifactByType(projectId, artifactType, fileName) {
  const url = buildDownloadUrl(projectId, artifactType);

  const res = await fetch(url, {
    headers: { ...buildHeaders(), Accept: '*/*' },
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Download failed (${res.status})`);
  }

  const blob = await res.blob();
  const bytes = blob.size;

  // Trigger browser file-save dialog
  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = objectUrl;
  anchor.download = fileName;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);

  // Release the object URL after a short delay
  setTimeout(() => URL.revokeObjectURL(objectUrl), 5_000);

  return { bytes };
}

/**
 * Fetch artifact content as plain text for in-browser preview.
 *
 * @param {string} projectId
 * @param {string} artifactType
 * @returns {Promise<string>}
 */
export async function fetchArtifactPreview(projectId, artifactType) {
  const url = buildDownloadUrl(projectId, artifactType);

  const res = await fetch(url, {
    headers: { ...buildHeaders(), Accept: 'text/plain, text/markdown, text/x-python' },
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Preview failed (${res.status})`);
  }

  return res.text();
}

/**
 * Download all five artifacts sequentially and return a summary.
 *
 * This deliberately runs one-at-a-time to avoid hammering the server
 * and to provide accurate per-file progress feedback.
 *
 * @param {string} projectId
 * @param {import('../utils/constants').ArtifactDefinition[]} definitions
 * @param {(key: string, state: 'downloading'|'done'|'error') => void} onProgress
 * @returns {Promise<{ totalBytes: number, downloaded: number, failed: number }>}
 */
export async function downloadAllArtifacts(projectId, definitions, onProgress) {
  let totalBytes = 0;
  let downloaded = 0;
  let failed = 0;

  for (const def of definitions) {
    onProgress(def.key, 'downloading');
    try {
      const { bytes } = await downloadArtifactByType(
        projectId,
        def.key,
        def.fileName,
      );
      totalBytes += bytes;
      downloaded++;
      onProgress(def.key, 'done');
      // Small delay between downloads to feel less aggressive
      await new Promise((r) => setTimeout(r, 300));
    } catch {
      failed++;
      onProgress(def.key, 'error');
    }
  }

  return { totalBytes, downloaded, failed };
}