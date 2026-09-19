import { useState, useEffect } from 'react';
import api from '../api/client';

export default function AssignmentsPage() {
  const [assignments, setAssignments] = useState([]);
  const [summary, setSummary] = useState(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [course, setCourse] = useState('');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [dueDate, setDueDate] = useState('');
  const [priority, setPriority] = useState('medium');
  const [aiTitle, setAiTitle] = useState('');
  const [aiDescription, setAiDescription] = useState('');
  const [aiDueDate, setAiDueDate] = useState('');
  const [aiHelp, setAiHelp] = useState('');

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const fetchAll = async () => {
    try {
      const r = await api.get('/assignments');
      setAssignments(r.data.assignments || []);
      const s = await api.get('/assignments/summary');
      setSummary(s.data);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };
  useEffect(() => { fetchAll(); }, []);

  const add = async () => {
    if (!course || !title || !dueDate) return;
    try {
      await api.post('/assignments', { course, title, description, due_date: dueDate, priority });
      setMessage('Assignment added.'); setCourse(''); setTitle(''); setDescription(''); setDueDate(''); setPriority('medium');
      fetchAll();
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };
  const complete = async (id) => { try { await api.put(`/assignments/${id}/complete`); fetchAll(); } catch {} };
  const del = async (id) => { try { await api.delete(`/assignments/${id}`); fetchAll(); } catch {} };
  const getAIHelp = async () => {
    if (!aiTitle || !aiDescription || !aiDueDate) return;
    try { const r = await api.post('/assignments/ai-help', { title: aiTitle, description: aiDescription, due_date: aiDueDate }); setAiHelp(r.data.help); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Assignments</h1>
          <p className="text-sm text-gray-500">Track coursework and deadlines</p>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}
        {message && <div className="text-sm text-green-400">{message}</div>}

        {summary && (
          <section className="grid grid-cols-3 gap-3">
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Total</p><p className="text-xl font-semibold text-white">{summary.total}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Pending</p><p className="text-xl font-semibold text-white">{summary.pending}</p></div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-4"><p className="text-xs text-gray-500 mb-1">Completed</p><p className="text-xl font-semibold text-white">{summary.completed}</p></div>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Add assignment</h2>
          <input type="text" placeholder="Course" value={course} onChange={(e) => setCourse(e.target.value)} className={`${inputCls} mb-3`} />
          <input type="text" placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} className={`${inputCls} mb-3`} />
          <textarea placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} className={`${inputCls} h-24 mb-3 resize-y`} />
          <div className="grid grid-cols-2 gap-3 mb-3">
            <input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} className={inputCls} />
            <select value={priority} onChange={(e) => setPriority(e.target.value)} className={inputCls}>
              <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option>
            </select>
          </div>
          <button onClick={add} className={btn}>Add</button>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Assignments</h2>
          {assignments.length > 0 ? (
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {assignments.map((a) => (
                <div key={a.id} className="bg-black border border-gray-800 rounded-xl p-4">
                  <div className="flex justify-between items-start gap-3 mb-2">
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-white truncate">{a.title}</p>
                      <p className="text-xs text-gray-500">{a.course}</p>
                      <p className="text-xs text-gray-500 mt-1">Due {a.due_date}</p>
                      <p className={`text-xs mt-0.5 ${a.days_remaining <= 2 ? 'text-red-400' : 'text-gray-500'}`}>
                        {a.days_remaining > 0 ? `${a.days_remaining} days left` : 'Overdue'}
                      </p>
                    </div>
                    <div className="flex gap-2 flex-shrink-0">
                      {a.status !== 'completed' && <button onClick={() => complete(a.id)} className="text-xs text-green-400 hover:text-green-300 border border-green-900 hover:border-green-600 rounded-lg px-3 py-1.5 transition">Complete</button>}
                      <button onClick={() => del(a.id)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Delete</button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No assignments.</p>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">AI help</h2>
          <input type="text" placeholder="Title" value={aiTitle} onChange={(e) => setAiTitle(e.target.value)} className={`${inputCls} mb-3`} />
          <textarea placeholder="Description" value={aiDescription} onChange={(e) => setAiDescription(e.target.value)} className={`${inputCls} h-24 mb-3 resize-y`} />
          <input type="date" value={aiDueDate} onChange={(e) => setAiDueDate(e.target.value)} className={`${inputCls} mb-3`} />
          <button onClick={getAIHelp} className={btn}>Get help</button>
          {aiHelp && <pre className="mt-4 bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-200 whitespace-pre-wrap font-sans">{aiHelp}</pre>}
        </section>
      </div>
    </div>
  );
}
