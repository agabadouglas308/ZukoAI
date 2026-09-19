import { useState, useEffect } from 'react';
import api from '../api/client';

export default function GatewayPage() {
  const [tab, setTab] = useState('attention');
  const [messages, setMessages] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [escalated, setEscalated] = useState([]);
  const [watcher, setWatcher] = useState({ running: false });
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [edits, setEdits] = useState({});
  const [channelFilter, setChannelFilter] = useState('');

  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";
  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";

  const fetchAll = async () => {
    setLoading(true);
    try {
      const [a, m, e, w] = await Promise.all([
        api.get('/gateway/approvals', { params: { status: 'pending' } }),
        api.get('/gateway/messages', { params: { limit: 80 } }),
        api.get('/gateway/escalated', { params: { limit: 50 } }),
        api.get('/gateway/watcher/status'),
      ]);
      setApprovals(a.data || []);
      setMessages(m.data || []);
      setEscalated(e.data || []);
      setWatcher(w.data || { running: false });
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    fetchAll();
    const t = setInterval(fetchAll, 8000);
    return () => clearInterval(t);
  }, []);

  const approve = async (id) => {
    if (!window.confirm('Send this message now?')) return;
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/gateway/approve', { approval_id: id });
      setMessage(`Sent via ${r.data.channel} to ${r.data.to}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const reject = async (id) => {
    setLoading(true); setMessage('');
    try {
      await api.post('/gateway/reject', { approval_id: id });
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const saveEdit = async (id, text) => {
    if (!text?.trim()) return;
    setLoading(true); setMessage('');
    try {
      await api.put('/gateway/approval/body', { approval_id: id, new_body: text });
      setEdits((p) => ({ ...p, [id]: undefined }));
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const draftNow = async (messageId) => {
    setLoading(true); setMessage('');
    try {
      await api.post('/gateway/draft', { message_id: messageId });
      setMessage('Draft created. Check Approvals.');
      await fetchAll();
      setTab('approvals');
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const retriageMsg = async (messageId) => {
    setLoading(true); setMessage('');
    try {
      const r = await api.post(`/gateway/retriage/${messageId}`);
      setMessage(`Re-triaged: ${r.data.action}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const pollNow = async () => {
    setLoading(true); setMessage('');
    try {
      const [g, t] = await Promise.all([
        api.post('/gateway/poll-gmail'),
        api.post('/gateway/poll-telegram'),
      ]);
      const gv = g.data.imported !== undefined
        ? `${g.data.imported} new (ignore ${g.data.ignore}, escalate ${g.data.escalate}, auto_draft ${g.data.auto_draft})`
        : (g.data.error || 'n/a');
      const tv = t.data.imported !== undefined
        ? `${t.data.imported} new (ignore ${t.data.ignore}, escalate ${t.data.escalate}, auto_draft ${t.data.auto_draft})`
        : (t.data.error || 'n/a');
      setMessage(`Gmail: ${gv} · Telegram: ${tv}`);
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const startWatcher = async () => {
    setLoading(true);
    try {
      await api.post('/gateway/watcher/start', null, { params: { interval_seconds: 180 } });
      fetchAll();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const stopWatcher = async () => {
    setLoading(true);
    try { await api.post('/gateway/watcher/stop'); fetchAll(); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const channelBadge = (c) =>
    c === 'email' ? 'border-blue-900 text-blue-400 bg-blue-950'
    : c === 'telegram' ? 'border-cyan-900 text-cyan-400 bg-cyan-950'
    : 'border-gray-800 text-gray-500';

  const triageBadge = (a) => {
    if (a === 'ignore') return 'border-gray-800 text-gray-500 bg-black';
    if (a === 'escalate') return 'border-red-900 text-red-400 bg-red-950';
    if (a === 'auto_draft') return 'border-green-900 text-green-400 bg-green-950';
    return 'border-gray-800 text-gray-500';
  };

  const urgencyBadge = (u) => {
    if (u === 'high') return 'text-red-400';
    if (u === 'medium') return 'text-yellow-400';
    return 'text-gray-500';
  };

  const filteredMessages = channelFilter
    ? messages.filter((m) => m.channel === channelFilter)
    : messages;

  const inbound = filteredMessages.filter((m) => m.direction === 'in');
  const outbound = filteredMessages.filter((m) => m.direction === 'out');

  const tabs = [
    { id: 'attention', label: `Needs attention (${escalated.length})` },
    { id: 'approvals', label: `Approvals (${approvals.length})` },
    { id: 'inbox', label: 'Inbox' },
    { id: 'sent', label: 'Sent' },
  ];

  return (
    <div className="p-6 pt-16">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Messaging Gateway</h1>
            <p className="text-sm text-gray-500">Zuko watches, triages, and proposes. Nothing sends without your approval.</p>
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
          <div className="flex flex-wrap gap-2 mb-4">
            <button onClick={pollNow} disabled={loading} className={btn}>Poll now</button>
            {watcher.running ? (
              <button onClick={stopWatcher} disabled={loading} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Stop watcher</button>
            ) : (
              <button onClick={startWatcher} disabled={loading} className={btnSec}>Start watcher (3 min)</button>
            )}
            <button onClick={fetchAll} disabled={loading} className={btnSec}>Refresh</button>
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs text-gray-400">
            <p>Last Gmail poll: {watcher.last_gmail_poll || 'never'}</p>
            <p>Last Telegram poll: {watcher.last_tg_poll || 'never'}</p>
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

        {tab === 'attention' && (
          <section className="space-y-3">
            {escalated.length > 0 ? (
              escalated.map((m) => (
                <div key={m.id} className="bg-gray-900 border border-red-900 rounded-2xl p-5">
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2 mb-2">
                        <span className={`text-xs px-2 py-0.5 rounded-lg border ${channelBadge(m.channel)}`}>{m.channel}</span>
                        <span className={`text-xs px-2 py-0.5 rounded-lg border ${triageBadge(m.triage_action)}`}>{m.triage_action}</span>
                        <span className={`text-xs ${urgencyBadge(m.triage_urgency)}`}>{m.triage_urgency}</span>
                      </div>
                      <p className="text-sm text-white truncate">From: {m.from_addr}</p>
                      {m.subject && <p className="text-xs text-gray-500 mt-0.5 truncate">{m.subject}</p>}
                      {m.triage_summary && <p className="text-sm text-gray-200 mt-2">{m.triage_summary}</p>}
                      {m.triage_reason && <p className="text-xs text-gray-500 mt-1">{m.triage_reason}</p>}
                    </div>
                    <span className="text-xs text-gray-500 whitespace-nowrap">{new Date(m.created_at).toLocaleString()}</span>
                  </div>

                  <p className="text-xs text-gray-400 bg-black border border-gray-800 rounded-xl p-3 whitespace-pre-wrap max-h-40 overflow-y-auto mb-3">{m.body?.slice(0, 800)}</p>

                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => draftNow(m.id)} disabled={loading} className={btn}>Draft a reply</button>
                    <button onClick={() => retriageMsg(m.id)} disabled={loading} className={btnSec}>Re-triage</button>
                  </div>
                </div>
              ))
            ) : <p className="text-sm text-gray-500 bg-gray-900 border border-gray-800 rounded-2xl p-6">Nothing escalated yet.</p>}
          </section>
        )}

        {tab === 'approvals' && (
          <section className="space-y-3">
            {approvals.length > 0 ? (
              approvals.map((a) => (
                <div key={a.id} className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="min-w-0">
                      <span className={`text-xs px-2 py-0.5 rounded-lg border whitespace-nowrap ${channelBadge(a.channel)}`}>{a.channel}</span>
                      <p className="text-sm text-white mt-2 truncate">To: {a.to_addr}</p>
                      {a.subject && <p className="text-xs text-gray-500 mt-0.5 truncate">Subject: {a.subject}</p>}
                      {a.reason && <p className="text-xs text-gray-600 mt-1">{a.reason}</p>}
                    </div>
                    <span className="text-xs text-gray-500 whitespace-nowrap">{new Date(a.created_at).toLocaleString()}</span>
                  </div>

                  <textarea
                    value={edits[a.id] !== undefined ? edits[a.id] : a.proposed_body}
                    onChange={(e) => setEdits((p) => ({ ...p, [a.id]: e.target.value }))}
                    rows={5}
                    className={`${inputCls} resize-y mb-3 font-mono`}
                  />

                  <div className="flex gap-2">
                    <button onClick={() => approve(a.id)} disabled={loading} className={btn}>Approve and send</button>
                    {edits[a.id] !== undefined && edits[a.id] !== a.proposed_body && (
                      <button onClick={() => saveEdit(a.id, edits[a.id])} disabled={loading} className={btnSec}>Save edit</button>
                    )}
                    <button onClick={() => reject(a.id)} disabled={loading} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Reject</button>
                  </div>
                </div>
              ))
            ) : <p className="text-sm text-gray-500 bg-gray-900 border border-gray-800 rounded-2xl p-6">No pending approvals.</p>}
          </section>
        )}

        {tab === 'inbox' && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm uppercase tracking-wider text-gray-500">Inbound</h2>
              <div className="flex gap-2">
                {['', 'email', 'telegram'].map((c) => (
                  <button key={c} onClick={() => setChannelFilter(c)}
                    className={`text-xs rounded-lg px-3 py-1.5 transition border ${channelFilter === c ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
                    {c || 'All'}
                  </button>
                ))}
              </div>
            </div>
            {inbound.length > 0 ? (
              <div className="space-y-2 max-h-[560px] overflow-y-auto">
                {inbound.map((m) => (
                  <div key={m.id} className="bg-black border border-gray-800 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <div className="flex gap-2 items-center">
                        <span className={`text-xs px-2 py-0.5 rounded-lg border ${channelBadge(m.channel)}`}>{m.channel}</span>
                        {m.triage_action && (
                          <span className={`text-xs px-2 py-0.5 rounded-lg border ${triageBadge(m.triage_action)}`}>{m.triage_action}</span>
                        )}
                      </div>
                      <span className="text-xs text-gray-500">{new Date(m.created_at).toLocaleString()}</span>
                    </div>
                    <p className="text-xs text-gray-500 truncate">From: {m.from_addr}</p>
                    {m.subject && <p className="text-sm text-white mt-1 truncate">{m.subject}</p>}
                    {m.triage_summary && <p className="text-xs text-gray-400 mt-1">{m.triage_summary}</p>}
                    <p className="text-xs text-gray-500 mt-2 whitespace-pre-wrap max-h-32 overflow-y-auto">{m.body?.slice(0, 300)}</p>
                    <div className="flex gap-2 mt-3">
                      <button onClick={() => draftNow(m.id)} disabled={loading} className={btnSec}>Draft reply</button>
                      <button onClick={() => retriageMsg(m.id)} disabled={loading} className={btnSec}>Re-triage</button>
                    </div>
                  </div>
                ))}
              </div>
            ) : <p className="text-sm text-gray-500">No inbound messages.</p>}
          </section>
        )}

        {tab === 'sent' && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Outbound</h2>
            {outbound.length > 0 ? (
              <div className="space-y-2 max-h-[560px] overflow-y-auto">
                {outbound.map((m) => (
                  <div key={m.id} className="bg-black border border-gray-800 rounded-xl p-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className={`text-xs px-2 py-0.5 rounded-lg border ${channelBadge(m.channel)}`}>{m.channel}</span>
                      <span className="text-xs text-gray-500">{new Date(m.created_at).toLocaleString()}</span>
                    </div>
                    <p className="text-xs text-gray-500 truncate">To: {m.to_addr}</p>
                    {m.subject && <p className="text-sm text-white mt-1 truncate">{m.subject}</p>}
                    <p className="text-xs text-gray-400 mt-2 whitespace-pre-wrap max-h-32 overflow-y-auto">{m.body?.slice(0, 300)}</p>
                    <p className="text-xs mt-2 text-gray-500">Status: {m.status}</p>
                  </div>
                ))}
              </div>
            ) : <p className="text-sm text-gray-500">No outbound messages.</p>}
          </section>
        )}
      </div>
    </div>
  );
}
