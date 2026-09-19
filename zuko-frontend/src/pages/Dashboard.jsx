import { Link } from 'react-router-dom';

const features = [
  { title: 'Command',        description: 'Chat with Zuko',        path: '/command',        tag: 'Core' },
  { title: 'Voice',          description: 'Voice control',          path: '/voice',          tag: 'Core' },
  { title: 'Jarvis',         description: 'Privileged access',      path: '/jarvis',         tag: 'Security' },
  { title: 'Email',          description: 'Send and read emails',   path: '/email',          tag: 'Comms' },
  { title: 'Alarms',         description: 'Manage alarms',          path: '/alarms',         tag: 'Utility' },
  { title: 'Weather',        description: 'Check weather',          path: '/weather',        tag: 'Utility' },
  { title: 'Mobile Money',   description: 'Transactions',           path: '/money',          tag: 'Finance' },
  { title: 'Jobs',           description: 'Search and apply',       path: '/jobs',           tag: 'Career' },
  { title: 'Code',           description: 'Generate and review',    path: '/code',           tag: 'Dev' },
  { title: 'Calendar',       description: 'Manage events',          path: '/calendar',       tag: 'Utility' },
  { title: 'Local Language', description: 'Write and translate',    path: '/local_language', tag: 'Comms' },
  { title: 'Social',         description: 'Post to networks',       path: '/social',         tag: 'Comms' },
  { title: 'Memory',         description: 'Recall facts',           path: '/memory',         tag: 'Core' },
  { title: 'Image Gen',      description: 'Create images',          path: '/image',          tag: 'Creative' },
  { title: 'Briefing',       description: 'Daily summary',          path: '/briefing',       tag: 'Utility' },
  { title: 'Phone',          description: 'Call contacts',          path: '/phone',          tag: 'Comms' },
  { title: 'Assignments',    description: 'Track homework',         path: '/assignments',    tag: 'Study' },
  { title: 'Health',         description: 'System health',          path: '/health',         tag: 'System' },
  { title: 'Goals',          description: 'Decompose goals',        path: '/goals',          tag: 'Autonomy' },
  { title: 'Sandbox',        description: 'Isolated execution',     path: '/sandbox',        tag: 'Autonomy' },
  { title: 'Tools',          description: 'Discovered tools',       path: '/tools',          tag: 'Autonomy' },
];

export default function Dashboard() {
  return (
    <div className="p-6 pt-16">
      <div className="max-w-6xl mx-auto">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-white mb-1">Dashboard</h1>
          <p className="text-sm text-gray-500">All systems and features</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {features.map((f) => (
            <Link
              key={f.path}
              to={f.path}
              className="group bg-gray-900 border border-gray-800 hover:border-blue-500 rounded-2xl p-5 transition"
            >
              <div className="flex items-start justify-between mb-3">
                <span className="text-xs uppercase tracking-wider text-gray-500">{f.tag}</span>
                <span className="text-gray-600 group-hover:text-blue-400 transition text-lg leading-none">→</span>
              </div>
              <h3 className="text-base font-medium text-white mb-1">{f.title}</h3>
              <p className="text-xs text-gray-500">{f.description}</p>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
