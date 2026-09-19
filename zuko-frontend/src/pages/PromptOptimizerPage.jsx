import { useState, useEffect } from 'react';
import api from '../api/client';

export default function PromptOptimizerPage() {
  const [prompt, setPrompt] = useState('');
  const [mode, setMode] = useState('clarify');
  const [targetFeature, setTargetFeature] = useState('');
  const [result, setResult] = useState(null);
  const [multiResults, setMultiResults] = useState(null);
  const [history, setHistory] = useState([]);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingMulti, setLoadingMulti] = useState(false);
  const [copied, setCopied] = useState('');

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-3 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const modes = [
    { id: 'clarify',   label: 'Clarify',   hint: 'Resolve ambiguity, add constraints' },
    { id: 'expand',    label: 'Expand',    hint: 'Add detail, structure, examples' },
    { id: 'constrain', label: 'Constrain', hint: 'Cut noise, tighten scope' },
    { id: 'formalize', label: 'Formalize', hint: 'Professional instructional tone' },
  ];

  const features = ['', 'email', 'jobs', 'code', 'social', 'briefing', 'memory', 'image_gen', 'tutor', 'local_language', 'calendar'];

  const fetchHistory = async () => {
    try {
      const r = await api.get('/prompt/history', { params: { limit: 30 } });
      setHistory(r.data || []);
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  useEffect(() => { fetchHistory(); }, []);

  const optimize = async () => {
    if (!prompt.trim()) return;
    setLoading(true); setResult(null); setMessage('');
    try {
      const r = await api.post('/prompt/optimize', { prompt, mode, target_feature: targetFeature });
      setResult(r.data);
      fetchHistory();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    } finally { setLoading(false); }
  };

  const optimizeMulti = async () => {
    if (!prompt.trim()) return;
    setLoadingMulti(true); setMultiResults(null); setMessage('');
    try {
      const r = await api.post('/prompt/optimize-multi', { prompt, target_feature: targetFeature });
      setMultiResults(r.data.results);
      fetchHistory();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    } finally { setLoadingMulti(false); }
  };

  const copyToClipboard = async (text, key) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(key);
      setTimeout(() => setCopied(''), 1500);
    } catch {}
  };

  const clearAll = async () => {
    if (!window.confirm('Clear all optimization history?')) return;
    try {
      await api.delete('/prompt/clear');
      setMessage('History cleared.');
      fetchHistory();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const loadFromHistory = (h) => {
    setPrompt(h.original);
    setMode(h.mode);
    setTargetFeature(h.target_feature || '');
    setResult({ original: h.original, optimized: h.optimized, reasoning: h.reasoning, mode: h.mode, target_feature: h.target_feature || '' });
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Prompt Optimizer</h1>
          <p className="text-sm text-gray-500">Rewrite rough prompts into clear, effective ones</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Input</h2>
          <textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Paste your rough prompt here..." rows={5} className={`${inputCls} resize-y mb-4`} />

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
            <div>
              <label className="block text-xs text-gray-500 mb-1.5">Mode</label>
              <select value={mode} onChange={(e) => setMode(e.target.value)} className={inputCls}>
                {modes.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs text-gray-500 mb-1.5">Target feature (optional)</label>
              <select value={targetFeature} onChange={(e) => setTargetFeature(e.target.value)} className={inputCls}>
                {features.map((f) => <option key={f} value={f}>{f || 'general'}</option>)}
              </select>
            </div>
          </div>

          <p className="text-xs text-gray-500 mb-4">{modes.find((m) => m.id === mode)?.hint}</p>

          <div className="flex flex-wrap gap-2">
            <button onClick={optimize} disabled={loading || !prompt.trim()} className={btn}>{loading ? 'Optimizing...' : 'Optimize'}</button>
            <button onClick={optimizeMulti} disabled={loadingMulti || !prompt.trim()} className={btn}>{loadingMulti ? 'Running all...' : 'Compare all modes'}</button>
          </div>
        </section>

        {result && !multiResults && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm uppercase tracking-wider text-gray-500">Result</h2>
              <span className="text-xs text-blue-400 border border-blue-900 rounded-lg px-2 py-0.5">{result.mode}</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <p className="text-xs text-gray-500 mb-2">Original</p>
                <div className="bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-400 whitespace-pre-wrap">{result.original}</div>
              </div>
              <div>
                <div className="flex items-center justify-between mb-2">
                  <p className="text-xs text-gray-500">Optimized</p>
                  <button onClick={() => copyToClipboard(result.optimized, 'main')} className={btnSec}>{copied === 'main' ? 'Copied' : 'Copy'}</button>
                </div>
                <div className="bg-black border border-blue-900 rounded-xl p-4 text-sm text-white whitespace-pre-wrap">{result.optimized}</div>
              </div>
            </div>
            {result.reasoning && (
              <div className="bg-black border border-gray-800 rounded-xl p-4">
                <p className="text-xs uppercase tracking-wider text-gray-500 mb-2">Reasoning</p>
                <p className="text-sm text-gray-300">{result.reasoning}</p>
              </div>
            )}
          </section>
        )}

        {multiResults && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">All modes</h2>
            <div className="space-y-4">
              {Object.entries(multiResults).map(([m, r]) => (
                <div key={m} className="bg-black border border-gray-800 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs text-blue-400 border border-blue-900 rounded-lg px-2 py-0.5">{m}</span>
                    <button onClick={() => copyToClipboard(r.optimized, m)} className={btnSec}>{copied === m ? 'Copied' : 'Copy'}</button>
                  </div>
                  {r.error ? <p className="text-sm text-red-400">{r.error}</p> : (
                    <>
                      <p className="text-sm text-white whitespace-pre-wrap mb-2">{r.optimized}</p>
                      {r.reasoning && <p className="text-xs text-gray-500">{r.reasoning}</p>}
                    </>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">History</h2>
            <div className="flex gap-2">
              <button onClick={fetchHistory} className={btnSec}>Refresh</button>
              <button onClick={clearAll} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Clear</button>
            </div>
          </div>
          {history.length > 0 ? (
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {history.map((h) => (
                <button key={h.id} onClick={() => loadFromHistory(h)} className="w-full text-left bg-black border border-gray-800 hover:border-blue-500 rounded-xl p-3 transition">
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-xs text-blue-400">{h.mode}</span>
                    <span className="text-xs text-gray-500">{new Date(h.created_at).toLocaleString()}</span>
                  </div>
                  <p className="text-xs text-gray-500 truncate mb-1">From: {h.original}</p>
                  <p className="text-sm text-gray-200 truncate">To: {h.optimized}</p>
                </button>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No optimizations yet.</p>}
        </section>
      </div>
    </div>
  );
}
