export default function ErrorAlert({ message, onDismiss }) {
  return (
    <div className="flex items-start gap-3 p-4 rounded-lg bg-red-50 border border-red-200">
      <span className="text-red-500 text-lg shrink-0">⚠️</span>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-red-800">Generation Failed</p>
        <p className="text-sm text-red-600 mt-0.5 break-words">{message}</p>
      </div>
      {onDismiss && (
        <button
          onClick={onDismiss}
          className="shrink-0 text-red-400 hover:text-red-600 text-lg leading-none"
        >
          ×
        </button>
      )}
    </div>
  );
}