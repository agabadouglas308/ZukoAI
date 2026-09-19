import { useState, useEffect } from 'react';
import api from '../api/client';

export default function HealthPage() {
  const [checks, setChecks] = useState([]);
  const [error, setError] = useState('');

  const fetchHealth = async () => {
    try { const r = await api.get('/health'); setChecks(Array.isArray(r.data) ? r.data : []); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  useEffect(() => {
    fetchHealth();
    const interval = setInterval(fetchHealth, 5000);
    return () => clearInterval(interval);
  }, []);

  const statusColor = (s) => s === 'healthy' ? 'bg-green-500' : s === 'degraded' ? 'bg-yellow-500' : 'bg-red-600';
  const hasCritical = checks.some((c) => c.status === 'critical');
  const hasDegraded = checks.some((c) => c.status === 'degraded');

  return (
    <div className="p-6 pt-16">
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">System Health</h1>
          <p className="text-sm text-gray-500">Live subsystem status</p>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}

        <section className={`border rounded-2xl p-4 ${hasCritical ? 'bg-red-950 border-red-900' : hasDegraded ? 'bg-yellow-950 border-yellow-900' : 'bg-green-950 border-green-900'}`}>
          <p className={`text-sm font-medium ${hasCritical ? 'text-red-300' : hasDegraded ? 'text-yellow-300' : 'text-green-300'}`}>
            {hasCritical ? 'Critical issues detected' : hasDegraded ? 'Degraded performance' : 'All systems operational'}
          </p>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
          <table className="w-full text-left">
            <thead className="bg-black text-xs uppercase tracking-wider text-gray-500">
              <tr>
                <th className="px-4 py-3 w-12">Status</th>
                <th className="px-4 py-3">Check</th>
                <th className="px-4 py-3">State</th>
                <th className="px-4 py-3">Since broken</th>
                <th className="px-4 py-3">Latency</th>
                <th className="px-4 py-3">Message</th>
              </tr>
            </thead>
            <tbody className="text-sm">
              {checks.map((c, idx) => (
                <tr key={idx} className="border-t border-gray-800">
                  <td className="px-4 py-3"><span className={`inline-block w-2.5 h-2.5 rounded-full ${statusColor(c.status)}`}></span></td>
                  <td className="px-4 py-3 text-white">{c.name}</td>
                  <td className="px-4 py-3 text-gray-400">{c.status}</td>
                  <td className="px-4 py-3 text-gray-500">{c.first_failed_at ? new Date(c.first_failed_at).toLocaleString() : '—'}</td>
                  <td className="px-4 py-3 text-gray-500">{c.latency_ms?.toFixed(0)} ms</td>
                  <td className="px-4 py-3 text-gray-400">{c.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {checks.length === 0 && <p className="p-4 text-sm text-gray-500">No health data yet. The monitor runs every 30 seconds.</p>}
        </section>
      </div>
    </div>
  );
}
