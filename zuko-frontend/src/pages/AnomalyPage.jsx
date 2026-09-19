import { useState, useEffect } from 'react';
import api from '../api/client';

export default function AnomalyPage() {
  const [baselines, setBaselines] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [paused, setPaused] = useState([]);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState('alerts');

  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const fetchAll = async () => {
    setLoading(true);
    try {
      const [b, a, p] = await Promise.all([
        api.get('/anomaly/baselines'),
        api.get('/anomaly/alerts', { params: { status: 'all', limit: 60 } }),
        api.get('/anomaly/paused'),
      ]);
      setBaselines(b.data || []);
      setAlerts(a.data || []);
      setPaused(p.data || []);
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    fetchAll();
    const t = setInterval(fetchAll, 8000);
    return () => clearInterval(t);
  }, []);

  const resume = async (feature) => {
    setLoading(true); setMessage('');
    try {
      await api.post('/anomaly/resume', { feature });
      setMessage(`Resumed: ${feature}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const manualPause = async () => {
    const feature = window.prompt('Feature to pause:');
    if (!feature) return;
    const reason = window.prompt('Reason:', 'manual') || 'manual';
    setLoading(true); setMessage('');
    try {
      await api.post('/anomaly/pause', { feature, reason, minutes: 30 });
      setMessage(`Paused: ${feature}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const clearAll = async () => {
    if (!window.confirm('Clear all anomaly data, alerts, baselines, and pauses?')) return;
    setLoading(true); setMessage('');
    try {
      await api.delete('/anomaly/clear');
      setMessage('Cleared.');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const statusPill = (s) => {
    if (s === 'open') return 'border-red-900 text-red-400 bg-red-950';
    if (s === 'resolved') return 'border-green-900 text-green-400 bg-green-950';
    return 'border-gray-800 text-gray-500';
  };

  const zColor = (z) => {
    const a = Math.abs(z);
    if (a > 4) return 'text-red-400';
    if (a > 3) return 'text-yellow-400';
    return 'text-gray-400';
  };

  const tabs = [
    { id: 'alerts', label: `Alerts (${alerts.filter(a => a.status === 'open').length} open)` },
    { id: 'paused', label: `Paused (${paused.length})` },
    { id: 'baselines', label: 'Baselines' },
  ];

  return (
    <div className="p-6 pt-16">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Anomaly Detection</h1>
            <p className="text-sm text-gray-500">Statistical watchdog over every feature's behaviour</p>
          </div>
          <div className="flex gap-2">
            <button onClick={manualPause} disabled={loading} className={btnSec}>Pause a feature</button>
            <button onClick={fetchAll} disabled={loading} className={btnSec}>Refresh</button>
            <button onClick={clearAll} disabled={loading} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Clear</button>
          </div>
        </div>

        {message && <div className="text-sm text-green-400 whitespace-pre-wrap">{message}</div>}

        <div className="flex gap-2 flex-wrap">
          {tabs.map((t) => (
            <button key={t.id} onClick={() => setTab(t.id)}
              className={`text-xs rounded-lg px-3 py-1.5 transition border ${tab === t.id ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
              {t.label}
            </button>
          ))}
        </div>

        {tab === 'alerts' && (
          <section className="space-y-3">
            {alerts.length > 0 ? alerts.map((a) => (
              <div key={a.id} className={`border rounded-2xl p-5 ${a.status === 'open' ? 'bg-red-950 border-red-900' : 'bg-gray-900 border-gray-800'}`}>
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="min-w-0">
                    <div className="flex gap-2 items-center mb-2 flex-wrap">
                      <span className="text-sm font-medium text-white">{a.feature}</span>
                      <span className="text-xs text-blue-400">/ {a.metric}</span>
                      <span className={`text-xs px-2 py-0.5 rounded-lg border ${statusPill(a.status)}`}>{a.status}</span>
                    </div>
                    <p className="text-xs text-gray-300">{a.detail}</p>
                  </div>
                  <span className="text-xs text-gray-500 whitespace-nowrap">{new Date(a.created_at).toLocaleString()}</span>
                </div>
                <div className="grid grid-cols-4 gap-3 text-xs">
                  <div><p className="text-gray-500">Observed</p><p className="text-white">{Number(a.observed).toFixed(2)}</p></div>
                  <div><p className="text-gray-500">Baseline</p><p className="text-white">{Number(a.baseline_mean).toFixed(2)}</p></div>
                  <div><p className="text-gray-500">Std</p><p className="text-white">{Number(a.baseline_std).toFixed(2)}</p></div>
                  <div><p className="text-gray-500">Z-score</p><p className={zColor(a.z_score)}>{Number(a.z_score).toFixed(2)}</p></div>
                </div>
              </div>
            )) : <p className="text-sm text-gray-500 bg-gray-900 border border-gray-800 rounded-2xl p-6">No alerts yet. The engine is learning baselines.</p>}
          </section>
        )}

        {tab === 'paused' && (
          <section className="space-y-3">
            {paused.length > 0 ? paused.map((p) => (
              <div key={p.feature} className="bg-gray-900 border border-yellow-900 rounded-2xl p-5">
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div>
                    <p className="text-sm font-medium text-white">{p.feature}</p>
                    <p className="text-xs text-yellow-300 mt-1">{p.reason}</p>
                  </div>
                  <button onClick={() => resume(p.feature)} disabled={loading} className={btn}>Resume</button>
                </div>
                <p className="text-xs text-gray-500">Paused at {new Date(p.paused_at).toLocaleString()} · auto-resumes {new Date(p.until).toLocaleString()}</p>
              </div>
            )) : <p className="text-sm text-gray-500 bg-gray-900 border border-gray-800 rounded-2xl p-6">No features paused.</p>}
          </section>
        )}

        {tab === 'baselines' && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6 overflow-x-auto">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Learned baselines</h2>
            {baselines.length > 0 ? (
              <table className="w-full text-left text-sm">
                <thead className="text-xs uppercase tracking-wider text-gray-500 border-b border-gray-800">
                  <tr>
                    <th className="py-2 pr-4">Feature</th>
                    <th className="py-2 pr-4">Metric</th>
                    <th className="py-2 pr-4">Mean</th>
                    <th className="py-2 pr-4">Std</th>
                    <th className="py-2 pr-4">Samples</th>
                    <th className="py-2 pr-4">Last value</th>
                  </tr>
                </thead>
                <tbody>
                  {baselines.map((b, i) => (
                    <tr key={i} className="border-b border-gray-800/50">
                      <td className="py-2 pr-4 text-white">{b.feature}</td>
                      <td className="py-2 pr-4 text-blue-400">{b.metric}</td>
                      <td className="py-2 pr-4 text-gray-300">{Number(b.mean).toFixed(3)}</td>
                      <td className="py-2 pr-4 text-gray-300">{Number(b.std).toFixed(3)}</td>
                      <td className="py-2 pr-4 text-gray-500">{b.sample_count}</td>
                      <td className="py-2 pr-4 text-gray-300">{Number(b.last_value).toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : <p className="text-sm text-gray-500">No baselines yet. Use any feature to populate.</p>}
          </section>
        )}
      </div>
    </div>
  );
}
