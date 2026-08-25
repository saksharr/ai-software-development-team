/**
 * ProblemStatementForm — the main project input form.
 */

import { useState } from 'react';

const LANGUAGE_OPTIONS = [
  'Python', 'JavaScript', 'TypeScript', 'Go', 'Java', 'C#', 'Ruby', 'PHP',
];

const EXAMPLES = [
  {
    name:         'Library Management System',
    description:  'A web application for managing books, members, and borrowing.',
    requirements: 'Build a library management system with book cataloguing, member management, borrowing/return tracking, overdue notifications, and an admin dashboard. Include user authentication with different roles (admin, librarian, member).',
  },
  {
    name:         'E-Commerce API',
    description:  'REST API backend for an online store.',
    requirements: 'Build a REST API for an e-commerce platform with product catalogue, shopping cart, order management, payment integration (Stripe), user authentication, and an admin panel. Include inventory tracking and email notifications.',
  },
  {
    name:         'Task Management App',
    description:  'Collaborative task and project management tool.',
    requirements: 'Build a task management application with projects, tasks, subtasks, due dates, priority levels, team collaboration, comments, file attachments, and progress tracking. Include email notifications and a REST API.',
  },
];

export default function ProblemStatementForm({ onSubmit, isLoading }) {
  const [formData, setFormData] = useState({
    name:         '',
    description:  '',
    requirements: '',
    language:     'Python',
    notes:        '',
  });
  const [errors, setErrors] = useState({});
  const [showAdvanced, setShowAdvanced] = useState(false);

  const validate = () => {
    const e = {};
    if (!formData.name.trim())
      e.name = 'Project name is required.';
    if (!formData.requirements.trim())
      e.requirements = 'Requirements are required.';
    else if (formData.requirements.trim().length < 20)
      e.requirements = 'Please provide at least 20 characters of requirements.';
    return e;
  };

  const handleChange = (field) => (e) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
    if (errors[field]) setErrors((prev) => ({ ...prev, [field]: '' }));
  };

  const handleExample = (example) => {
    setFormData((prev) => ({
      ...prev,
      name:         example.name,
      description:  example.description,
      requirements: example.requirements,
    }));
    setErrors({});
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length > 0) {
      setErrors(errs);
      return;
    }

    // Send canonical field names that match backend PipelineRunRequest
    onSubmit({
      project_name:        formData.name.trim(),
      project_description: formData.description.trim(),
      user_requirements:   formData.requirements.trim(),
      language:            formData.language,
      additional_notes:    formData.notes.trim(),
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-5">

      {/* Example buttons */}
      <div>
        <p className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-2">
          Quick examples
        </p>
        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((ex) => (
            <button
              key={ex.name}
              type="button"
              onClick={() => handleExample(ex)}
              className="px-3 py-1.5 text-xs rounded-full border border-brand-200
                         text-brand-700 bg-brand-50 hover:bg-brand-100 transition-colors"
            >
              {ex.name}
            </button>
          ))}
        </div>
      </div>

      {/* Project Name */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Project Name <span className="text-red-500">*</span>
        </label>
        <input
          type="text"
          value={formData.name}
          onChange={handleChange('name')}
          placeholder="e.g. Library Management System"
          className={`input w-full ${errors.name ? 'border-red-400 focus:ring-red-400' : ''}`}
          disabled={isLoading}
        />
        {errors.name && (
          <p className="text-red-500 text-xs mt-1">{errors.name}</p>
        )}
      </div>

      {/* Short Description */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Short Description
          <span className="ml-1 text-xs text-gray-400">(optional)</span>
        </label>
        <input
          type="text"
          value={formData.description}
          onChange={handleChange('description')}
          placeholder="One-line summary of what the project does"
          className="input w-full"
          disabled={isLoading}
        />
      </div>

      {/* Requirements */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Project Requirements <span className="text-red-500">*</span>
        </label>
        <textarea
          value={formData.requirements}
          onChange={handleChange('requirements')}
          rows={6}
          placeholder={
            'Describe what the software should do in detail.\n\n' +
            'Example:\nBuild a REST API for a library management system with:\n' +
            '- Book cataloguing (add, search, update, remove books)\n' +
            '- Member management with authentication\n' +
            '- Borrowing and return tracking\n' +
            '- Overdue notifications via email'
          }
          className={`input w-full resize-y font-mono text-sm
            ${errors.requirements ? 'border-red-400 focus:ring-red-400' : ''}`}
          disabled={isLoading}
        />
        {errors.requirements && (
          <p className="text-red-500 text-xs mt-1">{errors.requirements}</p>
        )}
        <p className="text-xs text-gray-400 mt-1">
          {formData.requirements.length} characters
          {formData.requirements.length < 20 && formData.requirements.length > 0
            ? ' (minimum 20)'
            : ''}
        </p>
      </div>

      {/* Advanced options toggle */}
      <div>
        <button
          type="button"
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="text-sm text-brand-600 hover:text-brand-700 font-medium"
        >
          {showAdvanced ? '▼' : '▶'} Advanced Options
        </button>
      </div>

      {showAdvanced && (
        <div className="space-y-4 pl-4 border-l-2 border-gray-100">
          {/* Language */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Target Language
            </label>
            <select
              value={formData.language}
              onChange={handleChange('language')}
              className="input w-full"
              disabled={isLoading}
            >
              {LANGUAGE_OPTIONS.map((lang) => (
                <option key={lang} value={lang}>{lang}</option>
              ))}
            </select>
          </div>

          {/* Additional Notes */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Additional Notes
              <span className="ml-1 text-xs text-gray-400">(optional)</span>
            </label>
            <textarea
              value={formData.notes}
              onChange={handleChange('notes')}
              rows={3}
              placeholder="Any extra constraints, preferences, or context for the AI team..."
              className="input w-full resize-y text-sm"
              disabled={isLoading}
            />
          </div>
        </div>
      )}

      {/* Submit */}
      <button
        type="submit"
        disabled={isLoading}
        className="w-full py-3 px-6 rounded-xl font-semibold text-white
                   bg-brand-600 hover:bg-brand-700 disabled:opacity-50
                   disabled:cursor-not-allowed transition-all text-base
                   flex items-center justify-center gap-2"
      >
        {isLoading ? (
          <>
            <span className="animate-spin">⚙️</span>
            Generating...
          </>
        ) : (
          <>
            🚀 Generate Software
          </>
        )}
      </button>
    </form>
  );
}