import { useState, useEffect } from 'react';
import api from '../api/client';

export default function HitlPage() {
  const [tab, setTab] = useState('pending');
  const [pending, setPending] = useState([]);
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState(null);
  const [sourceFilter, setSourceFilter] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";
  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";

  const fetchAll = async () => {
    setLoading(true);
    try {
      const params = {};
      if (sourceFilter) params.source = sourceFilter;
      const [p, h, s] = await Promise.all([
        api.get('/hitl/pending', { params }),
        api.get('/hitl/history', { params: { limit: 60 } }),
        api.get('/hitl/stats'),
      ]);
      setPending(p.data || []);
      setHistory(h.data || []);
      setStats(s.data);
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    fetchAll();
    const t = setInterval(fetchAll, 5000);
    return () => clearInterval(t);
  }, [sourceFilter]);

  const approve = async (id) => {
    if (!window.confirm('Execute this action now? It is irreversible.')) return;
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/hitl/approve', { proposal_id: id });
      setMessage(`Executed: ${r.data.status}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const reject = async (id) => {
    setLoading(true); setMessage('');
    try {
      await api.post('/hitl/reject', { proposal_id: id });
      setMessage('Rejected.');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const clearHistory = async () => {
    if (!window.confirm('Clear all decided proposals?')) return;
    setLoading(true); setMessage('');
    try {
      await api.delete('/hitl/history');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const riskPill = (r) => {
    if (r === 'high') return 'border-red-900 text-red-400 bg-red-950';
    if (r === 'low') return 'border-green-900 text-green-400 bg-green-950';
    return 'border-yellow-900 text-yellow-400 bg-yellow-950';
  };

  const sourcePill = (s) => {
    if (s === 'gateway') return 'border-blue-900 text-blue-400 bg-blue-950';
    if (s === 'browser') return 'border-purple-900 text-purple-400 bg-purple-950';
    if (s === 'file_watcher') return 'border-cyan-900 text-cyan-400 bg-cyan-950';
    return 'border-gray-800 text-gray-400 bg-black';
  };

  const statusPill = (s) => {
    if (s === 'approved') return 'border-green-900 text-green-400 bg-green-950';
    if (s === 'rejected') return 'border-gray-800 text-gray-500';
    if (s === 'failed') return 'border-red-900 text-red-400 bg-red-950';
    return 'border-gray-800 text-gray-500';
  };

  const sources = ['', 'gateway', 'browser', 'file_watcher', 'alarm', 'goal', 'jobs', 'email'];

  const tabs = [
    { id: 'pending', label: `Pending (${pending.length})` },
    { id: 'history', label: 'History' },
  ];

  return (
    <div className="p-6 pt-16">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Human in the Loop</h1>
            <p className="text-sm text-gray-500">Every pending action across every feature, in one place</p>
          </div>
          <button onClick={fetchAll} disabled={loading} className={btnSec}>{loading ? 'Loading' : 'Refresh'}</button>
        </div>

        {message && <div className="text-sm text-green-400 whitespace-pre-wrap">{message}</div>}

        {stats && (
          <section className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Pending</p><p className="text-xl font-semibold text-yellow-400">{stats.pending}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Approved</p><p className="text-xl font-semibold text-green-400">{stats.approved}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Rejected</p><p className="text-xl font-semibold text-gray-400">{stats.rejected}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Failed</p><p className="text-xl font-semibold text-red-400">{stats.failed}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Total</p><p className="text-xl font-semibold text-white">{stats.total}</p></div>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Source filter</h2>
            <div className="flex gap-2 flex-wrap">
              {sources.map((s) => (
                <button key={s} onClick={() => setSourceFilter(s)}
                  className={`text-xs rounded-lg px-3 py-1.5 transition border ${sourceFilter === s ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
                  {s || 'All'}
                </button>
              ))}
            </div>
          </div>
        </section>

        <div className="flex gap-2 flex-wrap">
          {tabs.map((t) => (
            <button key={t.id} onClick={() => setTab(t.id)}
              className={`text-xs rounded-lg px-3 py-1.5 transition border ${tab === t.id ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
              {t.label}
            </button>
          ))}
        </div>

        {tab === 'pending' && (
          <section className="space-y-3">
            {pending.length > 0 ? pending.map((p) => (
              <div key={p.id} className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap gap-2 items-center mb-2">
                      <span className={`text-xs px-2 py-0.5 rounded-lg border ${sourcePill(p.source)}`}>{p.source}</span>
                      <span className={`text-xs px-2 py-0.5 rounded-lg border ${riskPill(p.risk_level)}`}>{p.risk_level} risk</span>
                    </div>
                    <p className="text-sm text-white">{p.title}</p>
                    {p.description && <p className="text-xs text-gray-500 mt-1">{p.description}</p>}
                  </div>
                  <span className="text-xs text-gray-500 whitespace-nowrap">{new Date(p.created_at).toLocaleString()}</span>
                </div>

                {Object.keys(p.payload || {}).length > 0 && (
                  <pre className="bg-black border border-gray-800 rounded-lg p-3 text-xs text-gray-400 whitespace-pre-wrap max-h-32 overflow-y-auto mb-3">{JSON.stringify(p.payload, null, 2)}</pre>
                )}

                <div className="flex gap-2">
                  <button onClick={() => approve(p.id)} disabled={loading} className={btn}>Approve and execute</button>
                  <button onClick={() => reject(p.id)} disabled={loading} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Reject</button>
                </div>
              </div>
            )) : <p className="text-sm text-gray-500 bg-gray-900 border border-gray-800 rounded-2xl p-6">Nothing waiting for approval.</p>}
          </section>
        )}

        {tab === 'history' && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm uppercase tracking-wider text-gray-500">Decided</h2>
              <button onClick={clearHistory} disabled={loading} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Clear history</button>
            </div>
            {history.length > 0 ? (
              <div className="space-y-2 max-h-[600px] overflow-y-auto">
                {history.map((h) => (
                  <div key={h.id} className="bg-black border border-gray-800 rounded-xl p-4">
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div className="min-w-0">
                        <div className="flex gap-2 items-center mb-1 flex-wrap">
                          <span className={`text-xs px-2 py-0.5 rounded-lg border ${sourcePill(h.source)}`}>{h.source}</span>
                          <span className={`text-xs px-2 py-0.5 rounded-lg border ${statusPill(h.status)}`}>{h.status}</span>
                        </div>
                        <p className="text-sm text-white truncate">{h.title}</p>
                        {h.description && <p className="text-xs text-gray-500 truncate">{h.description}</p>}
                      </div>
                      <span className="text-xs text-gray-500 whitespace-nowrap">{h.decided_at ? new Date(h.decided_at).toLocaleString() : ''}</span>
                    </div>
                    {h.result && (
                      <pre className="bg-gray-950 border border-gray-800 rounded-lg p-3 text-xs text-gray-400 whitespace-pre-wrap max-h-40 overflow-y-auto">{typeof h.result === 'string' ? h.result : JSON.stringify(h.result, null, 2)}</pre>
                    )}
                  </div>
                ))}
              </div>
            ) : <p className="text-sm text-gray-500">No history yet.</p>}
          </section>
        )}
      </div>
    </div>
  );
}
