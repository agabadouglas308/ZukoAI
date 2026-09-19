import { useState, useEffect } from 'react';
import api from '../api/client';

export default function MemoryPage() {
  const [role, setRole] = useState('member');
  const [activeTab, setActiveTab] = useState('personal');
  const [recentMessages, setRecentMessages] = useState([]);
  const [facts, setFacts] = useState([]);
  const [teamFacts, setTeamFacts] = useState([]);
  const [classifiedFacts, setClassifiedFacts] = useState([]);
  const [summary, setSummary] = useState(null);
  const [reply, setReply] = useState('');
  const [contextUsed, setContextUsed] = useState('');
  const [factInput, setFactInput] = useState('');
  const [factCategory, setFactCategory] = useState('general');
  const [askInput, setAskInput] = useState('');
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  useEffect(() => {
    fetchRecent(); fetchSummary();
    if (activeTab === 'personal') fetchFacts();
    if (activeTab === 'team') fetchTeamFacts();
    if (activeTab === 'classified') fetchClassifiedFacts();
  }, [role, activeTab]);

  const fetchRecent = async () => {
    try { const r = await api.get('/memory/recent', { params: { role, limit: 10 } }); setRecentMessages(Array.isArray(r.data.messages) ? r.data.messages : []); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };
  const fetchFacts = async () => {
    try { const r = await api.get('/memory/facts', { params: { role, limit: 20, collection_type: 'personal' } }); setFacts(r.data.facts || []); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };
  const fetchTeamFacts = async () => {
    try { const r = await api.get('/memory/team', { params: { role, limit: 20 } }); setTeamFacts(r.data.team_facts || []); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };
  const fetchClassifiedFacts = async () => {
    try { const r = await api.get('/memory/classified', { params: { role, limit: 20 } }); setClassifiedFacts(r.data.classified_facts || []); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };
  const fetchSummary = async () => {
    try { const r = await api.get('/memory/summary', { params: { role } }); setSummary(r.data); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const saveFact = async (ct = 'personal') => {
    if (!factInput.trim()) return;
    try {
      await api.post('/memory/facts', { fact: factInput, category: factCategory, role, collection_type: ct });
      setFactInput(''); setMessage('Fact saved.');
      if (ct === 'personal') fetchFacts(); if (ct === 'team') fetchTeamFacts(); if (ct === 'classified') fetchClassifiedFacts();
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const askMemory = async () => {
    if (!askInput.trim()) return;
    try {
      const r = await api.post('/memory/ask', { prompt: askInput, role });
      setReply(r.data.reply); setContextUsed(r.data.context || '');
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const searchLongTerm = async () => {
    if (!searchQuery.trim()) return;
    try {
      const r = await api.post('/memory/search', { query: searchQuery, role, top_k: 5, collection_type: activeTab });
      setSearchResults(r.data.results || []);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const promoteMessage = async (id) => {
    try { await api.post('/memory/promote', { message_id: id, role }); setMessage('Promoted.'); fetchFacts(); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const clearMemory = async () => {
    if (!window.confirm('Clear ALL memory for this role?')) return;
    try {
      await api.delete('/memory/clear', { params: { role } });
      setRecentMessages([]); setFacts([]); setTeamFacts([]); setClassifiedFacts([]);
      setSummary(null); setReply(''); setContextUsed(''); setMessage('Memory cleared.');
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const renderFactList = (list, emptyText) => (
    list.length > 0 ? (
      <div className="space-y-2 max-h-80 overflow-y-auto">
        {list.map((fact, idx) => (
          <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
            <p className="text-xs text-blue-400 mb-0.5">{fact.metadata?.category || fact.category}</p>
            <p className="text-sm text-gray-100">{fact.text || fact.fact}</p>
            <p className="text-xs text-gray-600 mt-1">{fact.metadata?.timestamp || fact.timestamp}</p>
          </div>
        ))}
      </div>
    ) : <p className="text-sm text-gray-500">{emptyText}</p>
  );

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-end justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Memory</h1>
            <p className="text-sm text-gray-500">Short and long term recall</p>
          </div>
          <select value={role} onChange={(e) => setRole(e.target.value)} className="bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-3 py-2 text-sm text-white outline-none transition">
            <option value="owner">Owner</option><option value="admin">Admin</option><option value="member">Member</option><option value="user">User</option>
          </select>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}
        {message && <div className="text-sm text-green-400">{message}</div>}

        {summary && (
          <section className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Messages</p><p className="text-xl font-semibold text-white">{summary.messages}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Facts</p><p className="text-xl font-semibold text-white">{summary.facts}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Vector</p><p className="text-xl font-semibold text-white">{summary.vector_facts}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Classified</p><p className="text-xl font-semibold text-white">{summary.classified_facts}</p></div>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Ask Zuko</h2>
          <div className="flex gap-2">
            <input type="text" placeholder="Ask a question" value={askInput} onChange={(e) => setAskInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && askMemory()} className={inputCls} />
            <button onClick={askMemory} className={`${btn} whitespace-nowrap`}>Ask</button>
          </div>
          {reply && (
            <div className="mt-4 bg-black border border-gray-800 rounded-xl p-4">
              <p className="text-sm text-gray-200 whitespace-pre-wrap">{reply}</p>
              {contextUsed && (
                <div className="mt-3 pt-3 border-t border-gray-800">
                  <p className="text-xs text-gray-500 mb-1">Context used</p>
                  <pre className="text-xs text-gray-400 whitespace-pre-wrap font-mono">{contextUsed}</pre>
                </div>
              )}
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Search long term memory</h2>
          <div className="flex gap-2">
            <input type="text" placeholder="Search" value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && searchLongTerm()} className={inputCls} />
            <button onClick={searchLongTerm} className={`${btn} whitespace-nowrap`}>Search</button>
          </div>
          {searchResults.length > 0 && (
            <div className="mt-4 space-y-2">
              {searchResults.map((res, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                  <p className="text-xs text-blue-400 mb-0.5">{res.metadata?.category}</p>
                  <p className="text-sm text-gray-100">{res.text}</p>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex gap-2 mb-4">
            {['personal','team','classified'].map((t) => (
              <button key={t} onClick={() => setActiveTab(t)}
                className={`text-xs rounded-lg px-3 py-1.5 transition border ${activeTab === t ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </button>
            ))}
          </div>

          {activeTab === 'personal' && renderFactList(facts, 'No personal facts yet.')}
          {activeTab === 'team' && renderFactList(teamFacts, 'No team facts yet.')}
          {activeTab === 'classified' && renderFactList(classifiedFacts, 'No classified facts yet.')}

          <div className="mt-5">
            <p className="text-xs text-gray-500 mb-2">Add fact</p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <input type="text" placeholder="Enter fact" value={factInput} onChange={(e) => setFactInput(e.target.value)} className={`${inputCls} md:col-span-2`} />
              <select value={factCategory} onChange={(e) => setFactCategory(e.target.value)} className={inputCls}>
                <option value="general">General</option><option value="personal">Personal</option><option value="project">Project</option><option value="mission">Mission</option>
              </select>
            </div>
            <button onClick={() => saveFact(activeTab)} className={`${btn} mt-3`}>Save</button>
          </div>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Working memory</h2>
            <button onClick={fetchRecent} className={btnSec}>Refresh</button>
          </div>
          {recentMessages.length > 0 ? (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {recentMessages.map((msg, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                  <div className="flex justify-between items-center mb-1">
                    <p className="text-xs text-gray-500">{msg.role} · {msg.timestamp}</p>
                    <button onClick={() => promoteMessage(msg.id)} className="text-xs text-blue-400 hover:text-blue-300 transition">Promote</button>
                  </div>
                  <p className="text-sm text-gray-100">{msg.message}</p>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No recent messages.</p>}
        </section>

        <section className="bg-gray-900 border border-red-900 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-red-500 mb-4">Danger zone</h2>
          <button onClick={clearMemory} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-4 py-2 transition">Clear all memory for {role}</button>
        </section>
      </div>
    </div>
  );
}
