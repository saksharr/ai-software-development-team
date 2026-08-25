import { useState, useCallback, useRef } from 'react';
import { generateProject } from '../api/axiosClient';

/**
 * Possible states for the generation lifecycle.
 * @readonly
 * @enum {string}
 */
export const GenerationStatus = {
  IDLE: 'idle',
  LOADING: 'loading',
  SUCCESS: 'success',
  ERROR: 'error',
};

/**
 * Custom hook encapsulating the full generation lifecycle.
 *
 * @returns {{
 *   status: string,
 *   result: object|null,
 *   error: string|null,
 *   elapsed: number,
 *   startGeneration: (formData: object) => Promise<void>,
 *   reset: () => void,
 * }}
 */
export function useGeneration() {
  const [status, setStatus] = useState(GenerationStatus.IDLE);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [elapsed, setElapsed] = useState(0);
  const timerRef = useRef(null);

  /** Start a wall-clock timer that ticks every second. */
  const startTimer = useCallback(() => {
    const start = Date.now();
    timerRef.current = setInterval(() => {
      setElapsed(((Date.now() - start) / 1000));
    }, 1000);
  }, []);

  /** Stop the wall-clock timer. */
  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  /**
   * Fire the POST /generate call and manage lifecycle state.
   *
   * @param {{ problem_statement: string, project_name?: string, max_revision_iterations?: number }} formData
   */
  const startGeneration = useCallback(
    async (formData) => {
      setStatus(GenerationStatus.LOADING);
      setError(null);
      setResult(null);
      setElapsed(0);
      startTimer();

      try {
        const response = await generateProject(formData);
        const payload = response.data;

        if (payload.success && payload.data) {
          setResult(payload.data);
          setStatus(GenerationStatus.SUCCESS);
        } else {
          setError(payload.message || 'Generation failed.');
          setStatus(GenerationStatus.ERROR);
        }
      } catch (err) {
        const msg =
          err.response?.data?.message ||
          err.response?.data?.detail ||
          err.message ||
          'An unexpected error occurred.';
        setError(msg);
        setStatus(GenerationStatus.ERROR);
      } finally {
        stopTimer();
      }
    },
    [startTimer, stopTimer],
  );

  /** Reset everything to the initial IDLE state. */
  const reset = useCallback(() => {
    stopTimer();
    setStatus(GenerationStatus.IDLE);
    setResult(null);
    setError(null);
    setElapsed(0);
  }, [stopTimer]);

  return { status, result, error, elapsed, startGeneration, reset };
}