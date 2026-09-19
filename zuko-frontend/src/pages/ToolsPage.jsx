import { useState, useEffect } from 'react';
import api from '../api/client';

export default function ToolsPage() {
  const [tools, setTools] = useState([]);
  const [message, setMessage] = useState('');

  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSm = "text-xs text-gray-300 border border-gray-700 hover:border-blue-500 hover:text-blue-400 rounded-lg px-4 py-2 transition";

  const fetchTools = async () => {
    try { const r = await api.get('/tools/pending'); setTools(Array.isArray(r.data?.tools) ? r.data.tools : []); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
  };
  useEffect(() => { fetchTools(); }, []);

  const approve = async (id) => { try { const r = await api.post('/tools/approve', { tool_id: id }); setMessage(r.data.message); fetchTools(); } catch (err) { setMessage(err.response?.data?.detail || err.message); } };
  const test = async (id) => { try { const r = await api.post('/tools/test', { tool_id: id }); setMessage(r.data.success ? 'Test passed.' : 'Test failed: ' + (r.data.output || '')); fetchTools(); } catch (err) { setMessage(err.response?.data?.detail || err.message); } };
  const promote = async (id) => { try { const r = await api.post('/tools/promote', { tool_id: id }); setMessage(`${r.data.message}\n\nCommand: ${r.data.command}`); fetchTools(); } catch (err) { setMessage(err.response?.data?.detail || err.message); } };
  const retry = async (id) => { try { const r = await api.post('/tools/retry', { tool_id: id }); setMessage('Retry: ' + (r.data.result || '')); fetchTools(); } catch (err) { setMessage(err.response?.data?.detail || err.message); } };

  const statusColor = (s) => {
    if (s === 'pending') return 'border-yellow-900 text-yellow-400 bg-yellow-950';
    if (s === 'approved') return 'border-blue-900 text-blue-400 bg-blue-950';
    if (s === 'tested') return 'border-green-900 text-green-400 bg-green-950';
    if (s === 'promoted') return 'border-purple-900 text-purple-400 bg-purple-950';
    if (s === 'completed') return 'border-green-900 text-green-400 bg-green-950';
    return 'border-gray-800 text-gray-500';
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Tools</h1>
          <p className="text-sm text-gray-500">Review and approve discovered tools</p>
        </div>

        {message && <pre className="text-sm text-green-400 whitespace-pre-wrap font-sans">{message}</pre>}

        {tools.length > 0 ? (
          <div className="space-y-4">
            {tools.map((t) => (
              <section key={t.id} className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-white">{t.name}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{t.tool_type} · risk: {t.risk_level}</p>
                  </div>
                  <span className={`text-xs px-2 py-0.5 rounded-lg border whitespace-nowrap ${statusColor(t.status)}`}>{t.status}</span>
                </div>

                {t.description && <p className="text-sm text-gray-300 mb-3">{t.description}</p>}
                {t.source_url && <p className="text-xs text-gray-500 mb-1 break-all">Source: {t.source_url}</p>}
                {t.install_guide && <p className="text-xs text-gray-500 mb-1 break-all">Install: {t.install_guide}</p>}
                {t.original_command && <p className="text-xs text-gray-600 mb-3 break-all">Task: {t.original_command}</p>}

                <div className="flex flex-wrap gap-2 mt-3">
                  {t.status === 'pending' && <button onClick={() => approve(t.id)} className={btn}>Approve</button>}
                  {t.status === 'approved' && <button onClick={() => test(t.id)} className={btn}>Test in sandbox</button>}
                  {t.status === 'tested' && <button onClick={() => promote(t.id)} className={btn}>Promote</button>}
                  {t.status === 'promoted' && <button onClick={() => retry(t.id)} className={btn}>Retry task</button>}
                </div>

                {t.test_output && (
                  <div className="mt-4">
                    <p className="text-xs text-gray-500 mb-2">Test output</p>
                    <pre className="bg-black border border-gray-800 rounded-xl p-3 text-xs text-gray-300 font-mono whitespace-pre-wrap overflow-x-auto">{t.test_output}</pre>
                  </div>
                )}
              </section>
            ))}
          </div>
        ) : (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <p className="text-sm text-gray-500">No tool proposals. When Zuko hits a task it cannot do, a proposal will appear here.</p>
          </section>
        )}
      </div>
    </div>
  );
}
