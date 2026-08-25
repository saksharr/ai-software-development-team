import { StepStatus } from '../../utils/constants';

/**
 * Animated icon reflecting an agent step's status.
 *
 * @param {{ status: string, revisionIteration?: number }} props
 */
export default function AgentStepIcon({ status, revisionIteration = 0 }) {
  switch (status) {
    case StepStatus.COMPLETED:
      return (
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-green-100 text-green-600 ring-2 ring-green-300 animate-fade-in">
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        </span>
      );

    case StepStatus.RUNNING:
      return (
        <span className="relative flex h-8 w-8 items-center justify-center">
          {/* Pulsing outer ring */}
          <span className="absolute inset-0 rounded-full bg-brand-400/30 animate-ping" />
          {/* Spinning inner ring */}
          <span className="relative flex h-8 w-8 items-center justify-center rounded-full bg-brand-100 ring-2 ring-brand-400">
            <svg className="h-5 w-5 text-brand-600 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </span>
        </span>
      );

    case StepStatus.FAILED:
      return (
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-red-100 text-red-600 ring-2 ring-red-300 animate-fade-in">
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </span>
      );

    case StepStatus.REVISION:
      return (
        <span className="relative flex h-8 w-8 items-center justify-center">
          <span className="absolute inset-0 rounded-full bg-amber-400/20 animate-ping" />
          <span className="relative flex h-8 w-8 items-center justify-center rounded-full bg-amber-100 ring-2 ring-amber-400">
            <span className="text-sm">🔄</span>
          </span>
          {revisionIteration > 0 && (
            <span className="absolute -top-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-amber-500 text-white text-[10px] font-bold">
              {revisionIteration}
            </span>
          )}
        </span>
      );

    default: // PENDING
      return (
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-gray-100 text-gray-400 ring-2 ring-gray-200">
          <span className="h-2.5 w-2.5 rounded-full bg-gray-300" />
        </span>
      );
  }
}