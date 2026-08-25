import axios from 'axios';
import { API_BASE } from '../utils/constants';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 600_000,
  headers: { 'Content-Type': 'application/json' },
});

client.interceptors.request.use((config) => {
  const apiKey = localStorage.getItem('apiKey');
  if (apiKey) config.headers['X-API-Key'] = apiKey;
  return config;
});

client.interceptors.response.use(
  (r) => r,
  (err) => {
    const msg =
      err.response?.data?.detail ||
      err.response?.data?.message ||
      err.message;
    console.error(`[API ${err.response?.status || '?'}]`, msg, err.response?.data);
    return Promise.reject(err);
  },
);

/**
 * POST /generate — trigger pipeline.
 * Sends canonical field names that backend expects.
 *
 * @param {{ name: string, description: string, requirements: string, language?: string }} data
 */
export const generateProject = (data) =>
  client.post('/generate', {
    project_name:        data.project_name || data.name        || 'Untitled Project',
    project_description: data.project_description || data.description || '',
    user_requirements:   data.user_requirements || data.requirements || data.problem || '',
    language:            data.language || 'Python',
    additional_notes:    data.additional_notes || data.notes   || '',
  });

/** GET /generate/{id} — poll pipeline status. */
export const pollGenerationStatus = (projectId) =>
  client.get(`/generate/${encodeURIComponent(projectId)}`);

/** GET /generate/{id}/result — fetch full result after completion. */
export const getGenerationResult = (projectId) =>
  client.get(`/generate/${encodeURIComponent(projectId)}/result`);

/** GET /artifacts/{project_id} — list all artifacts. */
export const listArtifacts = (projectId) =>
  client.get(`/artifacts/${encodeURIComponent(projectId)}`);

/** Build download URL for an artifact type. */
export const getArtifactDownloadUrl = (projectId, type) =>
  `${API_BASE}/artifacts/${encodeURIComponent(projectId)}/${type}`;

export default client;