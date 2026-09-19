import { Link, useLocation } from 'react-router-dom';

const features = [
  { title: 'Dashboard',       path: '/' },
  { title: 'Command',         path: '/command' },
  { title: 'Voice',           path: '/voice' },
  { title: 'Jarvis',          path: '/jarvis' },
  { title: 'Email',           path: '/email' },
  { title: 'Alarms',          path: '/alarms' },
  { title: 'Weather',         path: '/weather' },
  { title: 'Mobile Money',    path: '/money' },
  { title: 'Jobs',            path: '/jobs' },
  { title: 'Code',            path: '/code' },
  { title: 'Calendar',        path: '/calendar' },
  { title: 'Local Language',  path: '/local_language' },
  { title: 'Social',          path: '/social' },
  { title: 'Memory',          path: '/memory' },
  { title: 'Image Gen',       path: '/image' },
  { title: 'Briefing',        path: '/briefing' },
  { title: 'Phone',           path: '/phone' },
  { title: 'Assignments',     path: '/assignments' },
  { title: 'Health',          path: '/health' },
  { title: 'Goals',           path: '/goals' },
  { title: 'Sandbox',         path: '/sandbox' },
  { title: 'Tools',           path: '/tools' },
  { title: 'Reflection',      path: '/reflection' },
  { title: 'Outcomes',        path: '/outcomes' },
  { title: 'Prompt Optimizer', path: '/prompt-optimizer' },
  { title: 'Prompt Lab',       path: '/prompt-lab' },
  { title: 'Browser',          path: '/browser' },
  { title: 'Gateway',          path: '/gateway' },
  { title: 'File Watcher',     path: '/files' },
  { title: 'Anomaly',          path: '/anomaly' },
  { title: 'HITL',             path: '/hitl' },
  { title: 'Plugins',          path: '/plugins' },
];

export default function Sidebar({ open, onClose }) {
  const location = useLocation();

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-20"
          onClick={onClose}
        ></div>
      )}

      <aside
        className={`fixed top-0 left-0 h-full w-64 bg-black text-white border-r border-gray-800 z-30 transition-transform transform ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="p-4">
          <div className="flex justify-between items-center mb-6">
            <h1 className="text-2xl font-bold">ZUKO AI</h1>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-white focus:outline-none"
              aria-label="Close sidebar"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          <nav className="space-y-2 overflow-y-auto max-h-[calc(100vh-100px)]">
            {features.map((item) => {
              const isActive = location.pathname === item.path;
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  onClick={onClose}
                  className={`block px-4 py-2 rounded ${
                    isActive ? 'bg-blue-600 text-white' : 'text-gray-300 hover:bg-gray-800'
                  }`}
                >
                  {item.title}
                </Link>
              );
            })}
          </nav>
        </div>
      </aside>
    </>
  );
}
