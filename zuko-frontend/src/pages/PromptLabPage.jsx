import { useState, useEffect } from 'react';
import api from '../api/client';

export default function PromptLabPage() {
  const [experiments, setExperiments] = useState([]);
  const [active, setActive] = useState(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const [newFeature, setNewFeature] = useState('');
  const [basePrompt, setBasePrompt] = useState('');
  const [numVariants, setNumVariants] = useState(1);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const fetchAll = async () => {
    setLoading(true);
    try {
      const r = await api.get('/prompt-lab/experiments');
      setExperiments(r.data || []);
      if (active) {
        const one = await api.get(`/prompt-lab/feature/${active.feature}`);
        setActive(one.data);
      }
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchAll(); }, []);

  const startExperiment = async () => {
    if (!newFeature.trim() || !basePrompt.trim()) return;
    setLoading(true);
    setMessage('');
    try {
      const r = await api.post('/prompt-lab/start', {
        feature: newFeature,
        base_prompt: basePrompt,
        num_variants: parseInt(numVariants),
      });
      setMessage(`Started. Variants created: ${r.data.variants_created.join(', ') || 'none'}`);
      setNewFeature(''); setBasePrompt(''); setNumVariants(1);
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const evaluate = async (feature, force = false) => {
    try {
      const r = await api.post(`/prompt-lab/evaluate/${feature}`, null, { params: { force } });
      const d = r.data;
      if (d.decision === 'winner_promoted') {
        setMessage(`Winner promoted: ${d.winner} (${d.winner_rate}% vs ${d.runner_up_rate}%)`);
      } else if (d.decision === 'no_clear_winner') {
        setMessage(`No clear winner yet. Gap: ${d.gap}%`);
      } else {
        setMessage(`Decision: ${d.decision} (need ${d.need || 0} samples per variant)`);
      }
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const promote = async (feature, variant) => {
    try {
      await api.post('/prompt-lab/promote', { feature, variant_name: variant });
      setMessage(`Promoted ${variant} for ${feature}.`);
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const reset = async (feature) => {
    if (!window.confirm(`Reset experiment for ${feature}? Keeps the control variant.`)) return;
    try {
      await api.delete(`/prompt-lab/reset/${feature}`);
      setMessage(`Reset ${feature}.`);
      setActive(null);
      fetchAll();
    } catch (err) {
      setMessage(err.response?.data?.detail || err.message);
    }
  };

  const statusPill = (s) => {
    if (s === 'winner') return 'border-green-900 text-green-400 bg-green-950';
    if (s === 'loser') return 'border-gray-800 text-gray-500';
    return 'border-blue-900 text-blue-400 bg-blue-950';
  };

  const rateColor = (r) => r >= 85 ? 'text-green-400' : r >= 60 ? 'text-yellow-400' : 'text-red-400';

  return (
    <div className="p-6 pt-16">
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Prompt Lab</h1>
          <p className="text-sm text-gray-500">A/B test system prompts and promote the winner from live outcomes</p>
        </div>

        {message && <div className="text-sm text-green-400 whitespace-pre-wrap">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Start a new experiment</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
            <input type="text" placeholder="Feature name (e.g. general_chat, tutor)" value={newFeature} onChange={(e) => setNewFeature(e.target.value)} className={`${inputCls} md:col-span-2`} />
            <input type="number" min="1" max="3" value={numVariants} onChange={(e) => setNumVariants(e.target.value)} className={inputCls} />
          </div>
          <textarea placeholder="Base system prompt (becomes the control variant)" value={basePrompt} onChange={(e) => setBasePrompt(e.target.value)} rows={4} className={`${inputCls} resize-y mb-3`} />
          <button onClick={startExperiment} disabled={loading} className={btn}>
            {loading ? 'Working...' : 'Start experiment'}
          </button>
          <p className="text-xs text-gray-500 mt-3">
            Control is registered from your base prompt. One or more variants are generated automatically with the same intent.
          </p>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Experiments</h2>
            <button onClick={fetchAll} className={btnSec}>{loading ? 'Loading' : 'Refresh'}</button>
          </div>

          {experiments.length > 0 ? (
            <div className="space-y-3">
              {experiments.map((exp) => (
                <div key={exp.feature} className="bg-black border border-gray-800 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div>
                      <p className="text-sm font-medium text-white">{exp.feature}</p>
                      <p className="text-xs text-gray-500 mt-0.5">
                        {exp.variants.length} variants
                        {exp.winner && <span className="text-green-400"> · winner: {exp.winner}</span>}
                      </p>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => setActive(active?.feature === exp.feature ? null : exp)} className={btnSec}>
                        {active?.feature === exp.feature ? 'Collapse' : 'Detail'}
                      </button>
                      <button onClick={() => evaluate(exp.feature)} className={btnSec}>Evaluate</button>
                      <button onClick={() => evaluate(exp.feature, true)} className={btnSec}>Force</button>
                      <button onClick={() => reset(exp.feature)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Reset</button>
                    </div>
                  </div>

                  <div className="space-y-2">
                    {exp.variants.map((v) => (
                      <div key={v.variant_name} className="bg-gray-950 border border-gray-800 rounded-lg p-3">
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-white font-medium">{v.variant_name}</span>
                            <span className={`text-xs px-2 py-0.5 rounded-lg border ${statusPill(v.status)}`}>{v.status}</span>
                          </div>
                          <div className="flex items-center gap-3 text-xs">
                            <span className="text-gray-500">{v.total} runs</span>
                            <span className={`font-semibold ${rateColor(v.success_rate)}`}>{v.success_rate}%</span>
                            <span className="text-gray-500">{(v.avg_duration_ms / 1000).toFixed(2)}s</span>
                          </div>
                        </div>
                        <div className="h-1 bg-gray-800 rounded-full overflow-hidden">
                          <div className={`h-full ${v.status === 'winner' ? 'bg-green-500' : 'bg-blue-500'}`} style={{ width: `${v.success_rate}%` }}></div>
                        </div>
                        {v.status !== 'winner' && (
                          <button onClick={() => promote(exp.feature, v.variant_name)} className="text-xs text-blue-400 hover:text-blue-300 mt-2 transition">
                            Promote this variant
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No experiments yet. Start one above.</p>}
        </section>

        {active && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Prompts for {active.feature}</h2>
            <div className="space-y-4">
              {active.variants.map((v) => (
                <div key={v.variant_name} className="bg-black border border-gray-800 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-white font-medium">{v.variant_name}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-lg border ${statusPill(v.status)}`}>{v.status}</span>
                  </div>
                  <pre className="text-xs text-gray-300 whitespace-pre-wrap font-mono">{v.prompt_text}</pre>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
