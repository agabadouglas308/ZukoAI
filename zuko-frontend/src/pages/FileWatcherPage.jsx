import { useState, useEffect } from 'react';
import api from '../api/client';

export default function FileWatcherPage() {
  const [folders, setFolders] = useState([]);
  const [files, setFiles] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [watcher, setWatcher] = useState({ running: false });
  const [newPath, setNewPath] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const fetchAll = async () => {
    setLoading(true);
    try {
      const [f, fi, p, w] = await Promise.all([
        api.get('/files/folders'),
        api.get('/files/files', { params: { limit: 60 } }),
        api.get('/files/proposals', { params: { status: 'pending' } }),
        api.get('/files/watcher/status'),
      ]);
      setFolders(f.data || []);
      setFiles(fi.data || []);
      setProposals(p.data || []);
      setWatcher(w.data || { running: false });
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    fetchAll();
    const t = setInterval(fetchAll, 6000);
    return () => clearInterval(t);
  }, []);

  const addFolder = async () => {
    if (!newPath.trim()) return;
    setLoading(true); setMessage('');
    try {
      await api.post('/files/folders', { path: newPath });
      setMessage(`Watching: ${newPath}`);
      setNewPath('');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const removeFolder = async (id) => {
    if (!window.confirm('Stop watching this folder?')) return;
    setLoading(true); setMessage('');
    try {
      await api.delete(`/files/folders/${id}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const scanNow = async () => {
    setLoading(true); setMessage('Scanning...');
    try {
      const r = await api.post('/files/scan', null, { timeout: 30000 });
      const parts = [`${r.data.new_files} new file(s)`];
      if (r.data.truncated) parts.push(`truncated at ${r.data.max_files}`);
      setMessage('Scan: ' + parts.join(' · '));
      fetchAll();
    } catch (err) {
      let msg = err.message;
      if (err.response?.data?.detail) msg = err.response.data.detail;
      else if (err.code === 'ECONNABORTED') msg = 'Scan timed out. Folder is too large.';
      setMessage(`Scan failed: ${msg}`);
    } finally { setLoading(false); }
  };

  const startWatcher = async () => {
    setLoading(true); setMessage('');
    try {
      await api.post('/files/watcher/start', null, { params: { interval: 30 } });
      setMessage('Watcher started.');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const stopWatcher = async () => {
    setLoading(true); setMessage('');
    try {
      await api.post('/files/watcher/stop');
      setMessage('Watcher stopped.');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const execute = async (id) => {
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/files/proposal/execute', { proposal_id: id });
      setMessage(`Executed: ${r.data.action}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const dismiss = async (id) => {
    setLoading(true); setMessage('');
    try {
      await api.post('/files/proposal/dismiss', { proposal_id: id });
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const rebuildProposal = async (fileId) => {
    setLoading(true); setMessage('');
    try {
      await api.post('/files/proposal/build', { file_id: fileId });
      setMessage('Proposal created.');
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const actionBadge = (a) => {
    if (a === 'summarise') return 'border-blue-900 text-blue-400 bg-blue-950';
    if (a === 'code_review') return 'border-purple-900 text-purple-400 bg-purple-950';
    if (a === 'jobs_analyse') return 'border-green-900 text-green-400 bg-green-950';
    if (a === 'describe_image') return 'border-yellow-900 text-yellow-400 bg-yellow-950';
    return 'border-gray-800 text-gray-500 bg-black';
  };

  const sizeFmt = (b) => {
    if (b < 1024) return `${b} B`;
    if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
    return `${(b / 1024 / 1024).toFixed(2)} MB`;
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">File Watcher</h1>
            <p className="text-sm text-gray-500">Zuko notices new files and proposes an action. Nothing runs until you approve.</p>
          </div>
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${watcher.running ? 'bg-green-500' : 'bg-gray-600'}`}></span>
            <span className={`text-xs ${watcher.running ? 'text-green-400' : 'text-gray-500'}`}>
              Watcher {watcher.running ? 'running' : 'stopped'}
            </span>
          </div>
        </div>

        {message && <div className="text-sm text-green-400 whitespace-pre-wrap">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Watched folders</h2>
          <div className="flex gap-2 mb-4">
            <input type="text" placeholder="/home/you/Documents/ZukoInbox" value={newPath} onChange={(e) => setNewPath(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && addFolder()} className={inputCls} />
            <button onClick={addFolder} disabled={loading} className={btn}>Add folder</button>
          </div>

          {folders.length > 0 ? (
            <div className="space-y-2 mb-4">
              {folders.map((f) => (
                <div key={f.id} className="bg-black border border-gray-800 rounded-xl p-3 flex justify-between items-center">
                  <div className="min-w-0">
                    <p className="text-sm text-white truncate">{f.path}</p>
                    <p className="text-xs text-gray-500 mt-0.5">added {new Date(f.added_at).toLocaleString()}</p>
                  </div>
                  <button onClick={() => removeFolder(f.id)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Remove</button>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500 mb-4">No folders registered.</p>}

          <div className="flex flex-wrap gap-2">
            <button onClick={scanNow} disabled={loading} className={btn}>Scan now</button>
            {watcher.running ? (
              <button onClick={stopWatcher} disabled={loading} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Stop watcher</button>
            ) : (
              <button onClick={startWatcher} disabled={loading} className={btnSec}>Start watcher (30s)</button>
            )}
            <button onClick={fetchAll} disabled={loading} className={btnSec}>Refresh</button>
          </div>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Pending proposals ({proposals.length})</h2>
          {proposals.length > 0 ? (
            <div className="space-y-3">
              {proposals.map((p) => (
                <div key={p.id} className="bg-black border border-gray-800 rounded-xl p-4">
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="min-w-0">
                      <div className="flex gap-2 items-center mb-2">
                        <span className={`text-xs px-2 py-0.5 rounded-lg border ${actionBadge(p.action)}`}>{p.action}</span>
                        <span className="text-xs text-gray-500">{p.reason}</span>
                      </div>
                      <p className="text-sm text-white truncate">{p.filename}</p>
                      <p className="text-xs text-gray-500 truncate">{p.path}</p>
                    </div>
                    <span className="text-xs text-gray-500 whitespace-nowrap">{new Date(p.created_at).toLocaleString()}</span>
                  </div>

                  {p.preview && (
                    <pre className="bg-gray-950 border border-gray-800 rounded-lg p-3 text-xs text-gray-400 whitespace-pre-wrap max-h-40 overflow-y-auto mb-3">{p.preview}</pre>
                  )}

                  <div className="flex gap-2">
                    <button onClick={() => execute(p.id)} disabled={loading} className={btn}>Execute</button>
                    <button onClick={() => dismiss(p.id)} disabled={loading} className={btnSec}>Dismiss</button>
                  </div>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No pending proposals.</p>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Detected files</h2>
          {files.length > 0 ? (
            <div className="space-y-2 max-h-[500px] overflow-y-auto">
              {files.map((f) => (
                <div key={f.id} className="bg-black border border-gray-800 rounded-xl p-3 flex justify-between items-start gap-3">
                  <div className="min-w-0">
                    <p className="text-sm text-white truncate">{f.filename}</p>
                    <p className="text-xs text-gray-500 truncate">{f.path}</p>
                    <p className="text-xs text-gray-600 mt-0.5">{sizeFmt(f.size_bytes)} · {f.status} · {new Date(f.detected_at).toLocaleString()}</p>
                  </div>
                  {f.status === 'detected' && (
                    <button onClick={() => rebuildProposal(f.id)} className={btnSec} disabled={loading}>Propose action</button>
                  )}
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No files detected yet.</p>}
        </section>
      </div>
    </div>
  );
}
