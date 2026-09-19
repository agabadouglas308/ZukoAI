import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { useState } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import CommandPage from './pages/CommandPage';
import VoicePage from './pages/VoicePage';
import JarvisPage from './pages/JarvisPage';
import EmailPage from './pages/EmailPage';
import AlarmsPage from './pages/AlarmsPage';
import WeatherPage from './pages/WeatherPage';
import MobileMoneyPage from './pages/MobileMoneyPage';
import JobsPage from './pages/JobsPage';
import CodePage from './pages/CodePage';
import CalendarPage from './pages/CalendarPage';
import LocalLanguagePage from './pages/LocalLanguagePage';
import SocialPage from './pages/SocialPage';
import MemoryPage from './pages/MemoryPage';
import ImageGenPage from './pages/ImageGenPage';
import BriefingPage from './pages/BriefingPage';
import PhonePage from './pages/PhonePage';
import AssignmentsPage from './pages/AssignmentsPage';
import HealthPage from './pages/HealthPage';
import GoalsPage from './pages/GoalsPage';
import SandboxPage from './pages/SandboxPage';
import ToolsPage from './pages/ToolsPage';
import ReflectionPage from './pages/ReflectionPage';
import OutcomesPage from './pages/OutcomesPage';
import PromptOptimizerPage from './pages/PromptOptimizerPage';
import PromptLabPage from './pages/PromptLabPage';
import BrowserPage from './pages/BrowserPage';
import GatewayPage from './pages/GatewayPage';
import FileWatcherPage from './pages/FileWatcherPage';
import AnomalyPage from './pages/AnomalyPage';
import HitlPage from './pages/HitlPage';
import PluginsPage from './pages/PluginsPage';

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-black text-white flex">
        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />

        <main className="flex-1 flex flex-col h-screen overflow-hidden">
          <button
            onClick={() => setSidebarOpen(true)}
            className="p-2 m-2 text-white bg-black border border-gray-700 rounded hover:bg-gray-800 focus:outline-none self-start"
            aria-label="Open sidebar"
          >
            <div className="space-y-1">
              <span className="block w-6 h-0.5 bg-white"></span>
              <span className="block w-6 h-0.5 bg-white"></span>
              <span className="block w-6 h-0.5 bg-white"></span>
            </div>
          </button>

          <div className="flex-1 overflow-y-auto">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/command" element={<CommandPage />} />
              <Route path="/voice" element={<VoicePage />} />
              <Route path="/jarvis" element={<JarvisPage />} />
              <Route path="/email" element={<EmailPage />} />
              <Route path="/alarms" element={<AlarmsPage />} />
              <Route path="/weather" element={<WeatherPage />} />
              <Route path="/money" element={<MobileMoneyPage />} />
              <Route path="/jobs" element={<JobsPage />} />
              <Route path="/code" element={<CodePage />} />
              <Route path="/calendar" element={<CalendarPage />} />
              <Route path="/local_language" element={<LocalLanguagePage />} />
              <Route path="/social" element={<SocialPage />} />
              <Route path="/memory" element={<MemoryPage />} />
              <Route path="/image" element={<ImageGenPage />} />
              <Route path="/briefing" element={<BriefingPage />} />
              <Route path="/phone" element={<PhonePage />} />
              <Route path="/assignments" element={<AssignmentsPage />} />
              <Route path="/health" element={<HealthPage />} />
              <Route path="/goals" element={<GoalsPage />} />
              <Route path="/sandbox" element={<SandboxPage />} />
              <Route path="/tools" element={<ToolsPage />} />
              <Route path="/reflection" element={<ReflectionPage />} />
              <Route path="/outcomes" element={<OutcomesPage />} />
              <Route path="/prompt-optimizer" element={<PromptOptimizerPage />} />
              <Route path="/prompt-lab" element={<PromptLabPage />} />
              <Route path="/browser" element={<BrowserPage />} />
              <Route path="/gateway" element={<GatewayPage />} />
              <Route path="/files" element={<FileWatcherPage />} />
              <Route path="/anomaly" element={<AnomalyPage />} />
              <Route path="/hitl" element={<HitlPage />} />
              <Route path="/plugins" element={<PluginsPage />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  );
}
