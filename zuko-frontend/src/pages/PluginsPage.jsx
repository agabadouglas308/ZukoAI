import { useState, useEffect } from 'react';
import api from '../api/client';

export default function PluginsPage() {
  const [tab, setTab] = useState('plugins');
  const [plugins, setPlugins] = useState([]);
  const [installs, setInstalls] = useState([]);
  const [taskInput, setTaskInput] = useState('');
  const [suggestion, setSuggestion] = useState(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const [manualName, setManualName] = useState('');
  const [manualPackage, setManualPackage] = useState('');
  const [manualModule, setManualModule] = useState('');
  const [manualFunction, setManualFunction] = useState('');
  const [manualDescription, setManualDescription] = useState('');

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const fetchAll = async () => {
    setLoading(true);
    try {
      const [p, i] = await Promise.all([
        api.get('/plugins/list'),
        api.get('/plugins/installs', { params: { limit: 60 } }),
      ]);
      setPlugins(p.data || []);
      setInstalls(i.data || []);
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    fetchAll();
    const t = setInterval(fetchAll, 8000);
    return () => clearInterval(t);
  }, []);

  const suggest = async () => {
    if (!taskInput.trim()) return;
    setLoading(true); setMessage(''); setSuggestion(null);
    try {
      const r = await api.post('/plugins/suggest', { task: taskInput });
      setSuggestion(r.data);
      setManualName(r.data.name || '');
      setManualPackage(r.data.package || '');
      setManualModule(r.data.entry_module || '');
      setManualFunction(r.data.entry_function || '');
      setManualDescription(r.data.description || '');
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const registerAndInstall = async () => {
    if (!manualName || !manualPackage || !manualModule) {
      setMessage('name, package, and entry_module are required.');
      return;
    }
    setLoading(true); setMessage('');
    try {
      await api.post('/plugins/register', {
        name: manualName,
        package: manualPackage,
        entry_module: manualModule,
        entry_function: manualFunction || null,
        description: manualDescription,
        capabilities: suggestion?.capabilities || [],
      });
      const r = await api.post('/plugins/install', { name: manualName });
      if (r.data.loaded) setMessage(`Installed and loaded: ${manualName}`);
      else setMessage(`Installed but load failed: ${r.data.error}`);
      setSuggestion(null);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const installExisting = async (name) => {
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/plugins/install', { name });
      if (r.data.loaded) setMessage(`Loaded: ${name}`);
      else setMessage(`Failed: ${r.data.error}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const unloadAll = async () => {
    if (!window.confirm('Unload all loaded plugins from memory? They stay installed on disk.')) return;
    setLoading(true); setMessage('');
    try {
      await api.post('/plugins/unload');
      setMessage('Unloaded.');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const installStatusPill = (s) => {
    if (s === 'installed') return 'border-green-900 text-green-400 bg-green-950';
    if (s === 'running') return 'border-yellow-900 text-yellow-400 bg-yellow-950';
    if (s === 'failed') return 'border-red-900 text-red-400 bg-red-950';
    return 'border-gray-800 text-gray-500';
  };

  const tabs = [
    { id: 'plugins', label: `Plugins (${plugins.length})` },
    { id: 'installs', label: 'Install log' },
  ];

  return (
    <div className="p-6 pt-16">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Plugin Manager</h1>
            <p className="text-sm text-gray-500">Install and load new Python capabilities mid-session. No restart required.</p>
          </div>
          <div className="flex gap-2">
            <button onClick={fetchAll} disabled={loading} className={btnSec}>Refresh</button>
            <button onClick={unloadAll} disabled={loading} className={btnSec}>Unload all</button>
          </div>
        </div>

        {message && <div className="text-sm text-green-400 whitespace-pre-wrap">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Suggest a plugin for a task</h2>
          <div className="flex gap-2 mb-4">
            <input type="text" placeholder="e.g. extract tables from a PDF research paper" value={taskInput} onChange={(e) => setTaskInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && suggest()} className={inputCls} />
            <button onClick={suggest} disabled={loading} className={btn}>Suggest</button>
          </div>

          {suggestion && (
            <div className="bg-black border border-gray-800 rounded-xl p-4 mb-4">
              <p className="text-xs uppercase tracking-wider text-gray-500 mb-2">Suggestion</p>
              <p className="text-sm text-white mb-1">{suggestion.name} · {suggestion.package}</p>
              <p className="text-xs text-gray-400 mb-2">{suggestion.description}</p>
              {suggestion.capabilities?.length > 0 && (
                <div className="flex flex-wrap gap-2 mb-3">
                  {suggestion.capabilities.map((c, i) => (
                    <span key={i} className="text-xs border border-blue-900 text-blue-400 bg-blue-950 rounded-lg px-2 py-0.5">{c}</span>
                  ))}
                </div>
              )}
              <p className="text-xs text-gray-500 mb-3">entry: {suggestion.entry_module}{suggestion.entry_function ? ` → ${suggestion.entry_function}` : ''}</p>
              <button onClick={registerAndInstall} disabled={loading} className={btn}>Register and install</button>
            </div>
          )}

          <details className="mt-2">
            <summary className="text-xs text-gray-400 cursor-pointer hover:text-white transition">Manual registration</summary>
            <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-3">
              <input type="text" placeholder="Plugin name (snake_case)" value={manualName} onChange={(e) => setManualName(e.target.value)} className={inputCls} />
              <input type="text" placeholder="Package (pip name)" value={manualPackage} onChange={(e) => setManualPackage(e.target.value)} className={inputCls} />
              <input type="text" placeholder="Entry module (import name)" value={manualModule} onChange={(e) => setManualModule(e.target.value)} className={inputCls} />
              <input type="text" placeholder="Entry function (optional)" value={manualFunction} onChange={(e) => setManualFunction(e.target.value)} className={inputCls} />
              <input type="text" placeholder="Description" value={manualDescription} onChange={(e) => setManualDescription(e.target.value)} className={`${inputCls} md:col-span-2`} />
            </div>
            <button onClick={registerAndInstall} disabled={loading} className={`${btn} mt-3`}>Register and install</button>
          </details>
        </section>

        <div className="flex gap-2 flex-wrap">
          {tabs.map((t) => (
            <button key={t.id} onClick={() => setTab(t.id)}
              className={`text-xs rounded-lg px-3 py-1.5 transition border ${tab === t.id ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
              {t.label}
            </button>
          ))}
        </div>

        {tab === 'plugins' && (
          <section className="space-y-3">
            {plugins.length > 0 ? plugins.map((p) => (
              <div key={p.name} className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap mb-1">
                      <span className="text-sm font-medium text-white">{p.name}</span>
                      <span className={`text-xs px-2 py-0.5 rounded-lg border ${p.installed ? 'border-green-900 text-green-400 bg-green-950' : 'border-gray-800 text-gray-500'}`}>
                        {p.installed ? 'loaded' : 'not loaded'}
                      </span>
                    </div>
                    <p className="text-xs text-gray-500">{p.package} · {p.entry_module}{p.entry_function ? ` → ${p.entry_function}` : ''}</p>
                    {p.description && <p className="text-xs text-gray-400 mt-1">{p.description}</p>}
                  </div>
                  {!p.installed && (
                    <button onClick={() => installExisting(p.name)} disabled={loading} className={btn}>Install</button>
                  )}
                </div>
                {p.capabilities?.length > 0 && (
                  <div className="flex flex-wrap gap-2 mt-2">
                    {p.capabilities.map((c, i) => (
                      <span key={i} className="text-xs border border-gray-800 text-gray-400 rounded-lg px-2 py-0.5">{c}</span>
                    ))}
                  </div>
                )}
              </div>
            )) : <p className="text-sm text-gray-500 bg-gray-900 border border-gray-800 rounded-2xl p-6">No plugins registered yet.</p>}
          </section>
        )}

        {tab === 'installs' && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Install log</h2>
            {installs.length > 0 ? (
              <div className="space-y-2 max-h-[560px] overflow-y-auto">
                {installs.map((i) => (
                  <div key={i.id} className="bg-black border border-gray-800 rounded-xl p-4">
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div>
                        <p className="text-sm text-white">{i.plugin_name} · {i.package}</p>
                        <p className="text-xs text-gray-500">{new Date(i.requested_at).toLocaleString()}</p>
                      </div>
                      <span className={`text-xs px-2 py-0.5 rounded-lg border ${installStatusPill(i.status)}`}>{i.status}</span>
                    </div>
                    {i.output && (
                      <pre className="bg-gray-950 border border-gray-800 rounded-lg p-3 text-xs text-gray-400 whitespace-pre-wrap max-h-40 overflow-y-auto">{i.output}</pre>
                    )}
                  </div>
                ))}
              </div>
            ) : <p className="text-sm text-gray-500">No install attempts yet.</p>}
          </section>
        )}
      </div>
    </div>
  );
}
