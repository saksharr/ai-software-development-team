import { EXAMPLE_PROJECTS } from '../../utils/constants';

/**
 * Grid of clickable example project cards.
 * @param {{ onSelect: (statement: string) => void }} props
 */
export default function ExampleProjects({ onSelect }) {
  return (
    <div>
      <h3 className="text-sm font-medium text-gray-500 mb-3">
        Or try an example
      </h3>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {EXAMPLE_PROJECTS.map((project) => (
          <button
            key={project.title}
            onClick={() => onSelect(project.statement)}
            className="text-left p-4 rounded-xl border border-gray-200
                       bg-white hover:border-brand-300 hover:bg-brand-50/50
                       transition-all duration-200 group"
          >
            <h4 className="text-sm font-semibold text-gray-900 group-hover:text-brand-700">
              {project.title}
            </h4>
            <p className="text-xs text-gray-500 mt-1 line-clamp-2">
              {project.statement}
            </p>
          </button>
        ))}
      </div>
    </div>
  );
}