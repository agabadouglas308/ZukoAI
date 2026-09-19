import { useState, useEffect } from 'react';
import api from '../api/client';

export default function SandboxPage() {
  const [command, setCommand] = useState('');
  const [timeout, setTimeoutVal] = useState(60);
  const [result, setResult] = useState('');
  const [message, setMessage] = useState('');
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-3 text-sm text-gray-200 placeholder-gray-600 outline-none transition font-mono resize-y";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const fetchLogs = async () => {
    try { const r = await api.get('/sandbox/logs'); setLogs(Array.isArray(r.data?.logs) ? r.data.logs : []); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); setLogs([]); }
  };
  useEffect(() => { fetchLogs(); }, []);

  const run = async () => {
    if (!command.trim()) return;
    setMessage(''); setLoading(true);
    try { const r = await api.post('/sandbox/run', { command, timeout }); setResult(r.data.output || 'No output'); fetchLogs(); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Sandbox</h1>
          <p className="text-sm text-gray-500">Isolated Docker execution</p>
        </div>

        {message && <div className="text-sm text-red-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Run command</h2>
          <textarea value={command} onChange={(e) => setCommand(e.target.value)} placeholder="e.g. python -c 'print(42)'" rows={4} className={`${inputCls} mb-3`} />
          <div className="flex gap-3 items-center mb-3">
            <label className="text-xs text-gray-500">Timeout (s)</label>
            <input type="number" value={timeout} onChange={(e) => setTimeoutVal(parseInt(e.target.value))} className="w-24 bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-3 py-2 text-sm text-white outline-none transition" />
          </div>
          <button onClick={run} disabled={loading} className={btn}>{loading ? 'Running...' : 'Run'}</button>

          {result && (
            <div className="mt-4">
              <p className="text-xs text-gray-500 mb-2">Output</p>
              <pre className="bg-black border border-gray-800 rounded-xl p-4 text-xs text-green-300 font-mono whitespace-pre-wrap overflow-x-auto">{result}</pre>
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Execution log</h2>
            <button onClick={fetchLogs} className="text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition">Refresh</button>
          </div>
          {logs.length > 0 ? (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {logs.map((log, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                  <p className="text-xs text-gray-500">{log.timestamp}</p>
                  <p className="text-xs text-gray-300 font-mono mt-1 break-all">{log.command}</p>
                  <p className="text-xs text-gray-500 mt-1">{log.status} · exit {log.exit_code}</p>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No executions yet.</p>}
        </section>
      </div>
    </div>
  );
}
