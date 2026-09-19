import { useState } from 'react';
import api from '../api/client';

export default function VoicePage() {
  const [status, setStatus] = useState('inactive');
  const [logs, setLogs] = useState([]);
  const [message, setMessage] = useState('');

  const start = async () => {
    try {
      await api.post('/voice/start');
      setStatus('active');
      setMessage('Voice listener started.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const stop = async () => {
    try {
      await api.post('/voice/stop');
      setStatus('inactive');
      setMessage('Voice listener stopped.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const fetchLogs = async () => {
    try {
      const res = await api.get('/voice/log');
      setLogs(Array.isArray(res.data) ? res.data : []);
      setMessage('Logs loaded.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const testMic = async () => {
    try {
      const res = await api.post('/voice/test_mic');
      setMessage(res.data.message);
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const testVoice = async () => {
    try {
      const res = await api.post('/voice/test_voice', { text: 'Testing voice output.' });
      setMessage(res.data.message);
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const simulateWake = async () => {
    try {
      const res = await api.post('/voice/wakeword/test');
      setMessage(res.data.message);
      fetchLogs();
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const isActive = status === 'active';
  const btnSecondary = "text-xs text-gray-300 border border-gray-700 hover:border-blue-500 hover:text-blue-400 rounded-lg px-4 py-2 transition";

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Voice</h1>
          <p className="text-sm text-gray-500">Wake word detection and speech interface</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Listener</h2>
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${isActive ? 'bg-green-500' : 'bg-gray-600'}`}></span>
              <span className={`text-xs ${isActive ? 'text-green-400' : 'text-gray-500'}`}>{isActive ? 'Active' : 'Inactive'}</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={start} disabled={isActive} className="bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">Start</button>
            <button onClick={stop} disabled={!isActive} className="bg-red-600 hover:bg-red-500 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">Stop</button>
            <button onClick={simulateWake} className={btnSecondary}>Simulate wake word</button>
            <button onClick={fetchLogs} className={btnSecondary}>Refresh logs</button>
          </div>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Test devices</h2>
          <div className="flex flex-wrap gap-2">
            <button onClick={testMic} className={btnSecondary}>Test microphone</button>
            <button onClick={testVoice} className={btnSecondary}>Test voice output</button>
          </div>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Event log</h2>
          {logs.length > 0 ? (
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {logs.slice().reverse().map((log, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                  <p className="text-xs text-blue-400 mb-0.5">{log.event}</p>
                  <p className="text-xs text-gray-300 break-words">{log.data}</p>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No events recorded.</p>}
        </section>
      </div>
    </div>
  );
}
