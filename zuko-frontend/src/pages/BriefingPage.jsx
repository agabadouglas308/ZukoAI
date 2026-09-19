import { useState } from 'react';
import api from '../api/client';

export default function BriefingPage() {
  const [briefing, setBriefing] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-4 py-2 transition";

  const load = async () => {
    setLoading(true); setMessage('');
    try { const r = await api.get('/briefing/content'); setBriefing(r.data.briefing); setMessage('Loaded.'); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };
  const send = async () => {
    setLoading(true); setMessage('');
    try { const r = await api.post('/briefing/send'); setBriefing(r.data.briefing); setMessage(r.data.message || 'Sent.'); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };
  const startSched = async () => {
    setLoading(true); setMessage('');
    try { const r = await api.post('/briefing/scheduler/start'); setMessage(r.data.message); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };
  const checkSched = async () => {
    setLoading(true); setMessage('');
    try { const r = await api.get('/briefing/scheduler/status'); setMessage(`Scheduler: ${r.data.status}`); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Briefing</h1>
          <p className="text-sm text-gray-500">Your daily summary</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Actions</h2>
          <div className="flex flex-wrap gap-2">
            <button onClick={load} disabled={loading} className={btn}>Load briefing</button>
            <button onClick={send} disabled={loading} className={btn}>Send now</button>
            <button onClick={startSched} disabled={loading} className={btnSec}>Start scheduler</button>
            <button onClick={checkSched} disabled={loading} className={btnSec}>Check scheduler</button>
          </div>
        </section>

        {briefing && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Today</h2>
            <pre className="bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-200 whitespace-pre-wrap font-sans">{briefing}</pre>
          </section>
        )}
      </div>
    </div>
  );
}
