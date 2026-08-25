import { Link, useLocation } from 'react-router-dom';

export default function Header() {
  const { pathname } = useLocation();

  return (
    <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
      <div className="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 font-bold text-gray-900">
          <span className="text-xl">🤖</span>
          <span>AI Dev Team</span>
        </Link>

        <nav className="flex items-center gap-1">
          <Link
            to="/"
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              pathname === '/'
                ? 'bg-brand-100 text-brand-700'
                : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
            }`}
          >
            Generate
          </Link>
          {pathname === '/results' && (
            <span className="px-3 py-1.5 rounded-lg text-sm font-medium
                             bg-green-100 text-green-700">
              Results
            </span>
          )}
        </nav>
      </div>
    </header>
  );
}