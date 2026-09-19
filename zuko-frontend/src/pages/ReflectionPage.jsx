import { useState, useEffect } from 'react';
import api from '../api/client';

export default function ReflectionPage() {
  const [reflections, setReflections] = useState([]);
  const [features, setFeatures] = useState([]);
  const [activeFeature, setActiveFeature] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const fetchAll = async () => {
    setLoading(true);
    try {
      const f = await api.get('/reflection/features');
      setFeatures(f.data || []);
      const params = activeFeature ? { feature: activeFeature } : {};
      const r = await api.get('/reflection/list', { params });
      setReflections(r.data || []);
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchAll(); }, [activeFeature]);

  const clearOne = async (feature) => {
    if (!window.confirm(`Clear all reflections for ${feature}?`)) return;
    try {
      await api.delete('/reflection/clear', { params: { feature } });
      setMessage(`Cleared ${feature}.`);
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const scoreColor = (s) => {
    if (s >= 8) return 'text-green-400 border-green-900 bg-green-950';
    if (s >= 5) return 'text-yellow-400 border-yellow-900 bg-yellow-950';
    return 'text-red-400 border-red-900 bg-red-950';
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Reflection</h1>
          <p className="text-sm text-gray-500">Zuko's private self-critiques, used to improve future runs</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Features tracked</h2>
            <button onClick={fetchAll} disabled={loading} className="text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition">
              {loading ? 'Loading' : 'Refresh'}
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => setActiveFeature('')} className={`text-xs rounded-lg px-3 py-1.5 transition border ${activeFeature === '' ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>All</button>
            {features.map((f) => (
              <button key={f} onClick={() => setActiveFeature(f)} className={`text-xs rounded-lg px-3 py-1.5 transition border ${activeFeature === f ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
                {f}
              </button>
            ))}
          </div>
        </section>

        <section className="space-y-3">
          {reflections.length > 0 ? (
            reflections.map((r) => (
              <div key={r.id} className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-white">{r.feature}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{r.created_at}</p>
                  </div>
                  <span className={`text-xs px-2 py-0.5 rounded-lg border whitespace-nowrap ${scoreColor(r.score)}`}>
                    score {r.score}
                  </span>
                </div>
                {r.critique && (
                  <div className="mb-3">
                    <p className="text-xs uppercase tracking-wider text-gray-500 mb-1">Critique</p>
                    <p className="text-sm text-gray-200">{r.critique}</p>
                  </div>
                )}
                {r.lesson && (
                  <div className="bg-black border border-gray-800 rounded-xl p-3 mb-3">
                    <p className="text-xs uppercase tracking-wider text-blue-400 mb-1">Lesson for next time</p>
                    <p className="text-sm text-gray-200">{r.lesson}</p>
                  </div>
                )}
                <button onClick={() => clearOne(r.feature)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">
                  Clear this feature
                </button>
              </div>
            ))
          ) : (
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
              <p className="text-sm text-gray-500">No reflections yet. They are generated automatically after features run.</p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
