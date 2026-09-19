import { useState, useEffect } from 'react';
import api from '../api/client';

export default function OutcomesPage() {
  const [timeframe, setTimeframe] = useState('7d');
  const [stats, setStats] = useState(null);
  const [board, setBoard] = useState([]);
  const [patterns, setPatterns] = useState([]);
  const [recent, setRecent] = useState([]);
  const [onlyFailures, setOnlyFailures] = useState(false);
  const [activeFeature, setActiveFeature] = useState('');
  const [expanded, setExpanded] = useState(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const fetchAll = async () => {
    setLoading(true);
    try {
      const [s, b, p] = await Promise.all([
        api.get('/outcomes/stats', { params: { timeframe } }),
        api.get('/outcomes/scoreboard', { params: { timeframe } }),
        api.get('/outcomes/patterns', { params: { timeframe: timeframe === 'all' ? '30d' : timeframe } }),
      ]);
      setStats(s.data);
      setBoard(b.data || []);
      setPatterns(p.data || []);

      const params = { limit: 100, only_failures: onlyFailures, timeframe };
      if (activeFeature) params.feature = activeFeature;
      const r = await api.get('/outcomes/recent', { params });
      setRecent(r.data || []);
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchAll(); }, [timeframe, onlyFailures, activeFeature]);

  const disableFeature = async (feature) => {
    const reason = window.prompt(`Reason for disabling "${feature}"?`, 'manual');
    if (reason === null) return;
    try {
      await api.post('/outcomes/disable', { feature, reason });
      setMessage(`Disabled: ${feature}`);
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const enableFeature = async (feature) => {
    try {
      await api.post('/outcomes/enable', { feature, reason: 'manual' });
      setMessage(`Enabled: ${feature}`);
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const resetFeature = async (feature) => {
    if (!window.confirm(`Reset all history and state for "${feature}"?`)) return;
    try {
      await api.delete('/outcomes/reset', { params: { feature } });
      setMessage(`Reset: ${feature}`);
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const statusPill = (status) => {
    if (status === 'disabled') return 'border-gray-700 text-gray-400 bg-gray-900';
    if (status === 'critical') return 'border-red-900 text-red-400 bg-red-950';
    if (status === 'warning') return 'border-yellow-900 text-yellow-400 bg-yellow-950';
    return 'border-green-900 text-green-400 bg-green-950';
  };

  const rateColor = (r) => r >= 90 ? 'text-green-400' : r >= 70 ? 'text-yellow-400' : 'text-red-400';
  const outcomeDot = (o) => o === 'success' ? 'bg-green-500' : o === 'partial' ? 'bg-yellow-500' : 'bg-red-500';

  const timeframes = ['1h', '24h', '7d', '30d', 'all'];

  return (
    <div className="p-6 pt-16">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Feature Scoreboard</h1>
            <p className="text-sm text-gray-500">Usage, success rate, errors, and auto-disable state</p>
          </div>
          <div className="flex gap-2">
            {timeframes.map((t) => (
              <button key={t} onClick={() => setTimeframe(t)}
                className={`text-xs rounded-lg px-3 py-1.5 transition border ${timeframe === t ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
                {t}
              </button>
            ))}
          </div>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        {stats && (
          <section className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Total</p><p className="text-xl font-semibold text-white">{stats.total}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Success</p><p className={`text-xl font-semibold ${rateColor(stats.success_rate)}`}>{stats.success_rate}%</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Ok</p><p className="text-xl font-semibold text-green-400">{stats.success}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Failed</p><p className="text-xl font-semibold text-red-400">{stats.failure}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Avg time</p><p className="text-xl font-semibold text-white">{(stats.avg_duration_ms / 1000).toFixed(2)}s</p></div>
          </section>
        )}

        {patterns.length > 0 && (
          <section className="bg-red-950 border border-red-900 rounded-2xl p-5">
            <h2 className="text-sm uppercase tracking-wider text-red-400 mb-3">Active patterns</h2>
            <div className="space-y-2">
              {patterns.map((p, idx) => (
                <div key={idx} className="flex items-start gap-3">
                  <span className={`w-1.5 h-1.5 rounded-full mt-2 ${p.severity === 'critical' ? 'bg-red-500' : 'bg-yellow-500'}`}></span>
                  <div>
                    <p className="text-sm text-white">{p.feature}</p>
                    <p className="text-xs text-red-300">{p.kind} · {p.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Features</h2>
            <button onClick={fetchAll} disabled={loading} className={btnSec}>{loading ? 'Loading' : 'Refresh'}</button>
          </div>

          {board.length > 0 ? (
            <div className="space-y-3">
              {board.map((f) => (
                <div key={f.feature} className="bg-black border border-gray-800 rounded-xl p-4">
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="min-w-0">
                      <button onClick={() => setActiveFeature(f.feature === activeFeature ? '' : f.feature)}
                        className={`text-sm font-medium ${activeFeature === f.feature ? 'text-blue-400' : 'text-white hover:text-blue-400'} transition`}>
                        {f.feature}
                      </button>
                      <p className="text-xs text-gray-500 mt-0.5">
                        {f.total} runs · {(f.avg_duration_ms / 1000).toFixed(2)}s avg
                        {f.consecutive_failures > 0 && ` · ${f.consecutive_failures} consecutive failures`}
                      </p>
                    </div>
                    <span className={`text-xs px-2 py-0.5 rounded-lg border whitespace-nowrap ${statusPill(f.status)}`}>
                      {f.status}
                    </span>
                  </div>

                  <div className="flex items-center gap-3 mb-2">
                    <div className="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                      <div className="h-full bg-green-500" style={{ width: `${f.success_rate}%` }}></div>
                    </div>
                    <span className={`text-xs font-semibold ${rateColor(f.success_rate)}`}>{f.success_rate}%</span>
                  </div>

                  <div className="flex gap-3 text-xs text-gray-500">
                    <span className="text-green-400">{f.success} ok</span>
                    <span className="text-yellow-400">{f.partial} partial</span>
                    <span className="text-red-400">{f.failure} failed</span>
                  </div>

                  {f.disabled && (
                    <div className="mt-3 bg-red-950 border border-red-900 rounded-lg p-2 text-xs text-red-300">
                      Disabled: {f.disabled_reason || 'repeated failures'} · since {f.disabled_at ? new Date(f.disabled_at).toLocaleString() : 'unknown'}
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2 mt-3">
                    {f.disabled ? (
                      <button onClick={() => enableFeature(f.feature)} className="text-xs text-green-400 hover:text-green-300 border border-green-900 hover:border-green-600 rounded-lg px-3 py-1.5 transition">Enable</button>
                    ) : (
                      <button onClick={() => disableFeature(f.feature)} className="text-xs text-yellow-400 hover:text-yellow-300 border border-yellow-900 hover:border-yellow-600 rounded-lg px-3 py-1.5 transition">Disable</button>
                    )}
                    <button onClick={() => resetFeature(f.feature)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Reset</button>
                    <button onClick={() => setExpanded(expanded === f.feature ? null : f.feature)} className="text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition">
                      {expanded === f.feature ? 'Hide last error' : 'Show last error'}
                    </button>
                  </div>

                  {expanded === f.feature && f.last_error && (
                    <pre className="mt-3 bg-gray-950 border border-gray-800 rounded-lg p-3 text-xs text-red-300 whitespace-pre-wrap max-h-40 overflow-y-auto font-mono">{f.last_error}</pre>
                  )}
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No runs recorded yet. Try any feature to populate the board.</p>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">
              Recent {onlyFailures ? 'failures' : 'activity'}{activeFeature && ` · ${activeFeature}`}
            </h2>
            <div className="flex gap-2">
              <button onClick={() => setOnlyFailures(!onlyFailures)}
                className={`text-xs rounded-lg px-3 py-1.5 transition border ${onlyFailures ? 'bg-red-600 border-red-600 text-white' : 'border-gray-700 text-gray-400 hover:border-red-500 hover:text-red-400'}`}>
                {onlyFailures ? 'Failures only' : 'Show failures'}
              </button>
              {activeFeature && <button onClick={() => setActiveFeature('')} className={btnSec}>Clear</button>}
            </div>
          </div>

          {recent.length > 0 ? (
            <div className="space-y-2 max-h-[420px] overflow-y-auto">
              {recent.map((r) => (
                <div key={r.id} className="bg-black border border-gray-800 rounded-xl p-3 flex items-start gap-3">
                  <span className={`w-2 h-2 rounded-full mt-1.5 flex-shrink-0 ${outcomeDot(r.outcome)}`}></span>
                  <div className="min-w-0 flex-1">
                    <div className="flex justify-between items-start gap-3">
                      <p className="text-sm text-white truncate">{r.feature}</p>
                      <span className="text-xs text-gray-500 whitespace-nowrap">{new Date(r.created_at).toLocaleString()}</span>
                    </div>
                    {r.input_summary && <p className="text-xs text-gray-500 mt-1 truncate">Input: {r.input_summary}</p>}
                    <p className="text-xs text-gray-600 mt-1">{r.outcome} · {r.role} · {(r.duration_ms / 1000).toFixed(2)}s</p>
                  </div>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No entries match this filter.</p>}
        </section>
      </div>
    </div>
  );
}
