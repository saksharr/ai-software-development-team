import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import ProblemStatementForm from '../components/input/ProblemStatementForm';
import RealtimeDashboard from '../components/realtime/RealtimeDashboard';
import ErrorAlert from '../components/common/ErrorAlert';
import { useRealtimeGeneration, GenPhase } from '../hooks/useRealtimeGeneration';

export default function ProjectInputPage() {
  const navigate = useNavigate();
  const {
    phase, wsState, result, error, elapsed,
    startGeneration, reset, isLoading, isComplete,
  } = useRealtimeGeneration();

  useEffect(() => {
    // Guard: only redirect when generation is truly complete AND result exists.
    // After reset(), result is null so this will not fire and the user stays on '/'.
    if (isComplete && result) {
      const t = setTimeout(() => navigate('/results', { state: { result } }), 1500);
      return () => clearTimeout(t);
    }
  }, [isComplete, result, navigate]);

  return (
    <div className="max-w-3xl mx-auto">
      {!isLoading && phase === GenPhase.IDLE && (
        <div className="text-center mb-10">
          <h1 className="text-4xl font-extrabold text-gray-900 tracking-tight">
            Build Software with AI
          </h1>
          <p className="mt-3 text-lg text-gray-500 max-w-xl mx-auto">
            Describe your project and five specialised AI agents will generate
            requirements, architecture, code, tests, and documentation in real time.
          </p>
        </div>
      )}

      {isLoading || isComplete ? (
        <RealtimeDashboard
          wsState={wsState}
          elapsed={elapsed}
          onCancel={reset}
        />
      ) : (
        <div className="card p-6 sm:p-8">
          {error && (
            <div className="mb-6">
              <ErrorAlert message={error} onDismiss={reset} />
            </div>
          )}
          <ProblemStatementForm
            onSubmit={startGeneration}
            isLoading={false}
          />
        </div>
      )}
    </div>
  );
}