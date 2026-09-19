import { useState, useEffect } from 'react';
import api from '../api/client';

export default function GoalsPage() {
  const [goalInput, setGoalInput] = useState('');
  const [currentPlan, setCurrentPlan] = useState(null);
  const [currentGoalId, setCurrentGoalId] = useState(null);
  const [message, setMessage] = useState('');
  const [goalsList, setGoalsList] = useState([]);
  const [executed, setExecuted] = useState(false);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const fetchGoals = async () => {
    try { const r = await api.get('/goals/list'); setGoalsList(r.data.goals || []); } catch {}
  };
  useEffect(() => { fetchGoals(); }, []);

  const decompose = async () => {
    if (!goalInput.trim()) return;
    setMessage('');
    try { const r = await api.post('/goals/decompose', { goal: goalInput }); setCurrentPlan(r.data.plan); setCurrentGoalId(r.data.goal_id); setExecuted(false); setMessage('Plan generated.'); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
  };
  const approve = async () => {
    if (!currentGoalId) return;
    setMessage('Executing...');
    try { await api.post('/goals/approve', { goal_id: currentGoalId }); setExecuted(true); setMessage('Goal executed.'); fetchGoals(); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
  };
  const del = async (id) => { try { await api.delete(`/goals/${id}`); fetchGoals(); } catch {} };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Goals</h1>
          <p className="text-sm text-gray-500">Decompose vague goals into executable plans</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">New goal</h2>
          <input type="text" placeholder="What do you want to achieve?" value={goalInput} onChange={(e) => setGoalInput(e.target.value)} className={`${inputCls} mb-3`} />
          <button onClick={decompose} className={btn}>Decompose</button>
        </section>

        {currentPlan && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Generated plan</h2>
            <p className="text-xs text-gray-500 mb-4">Goal: {currentPlan.goal}</p>

            {currentPlan.epics?.length > 0 && (
              <div className="mb-4">
                <p className="text-xs uppercase tracking-wider text-gray-500 mb-2">Epics</p>
                <div className="space-y-2">
                  {currentPlan.epics.map((epic, idx) => (
                    <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                      <p className="text-sm font-medium text-white">{epic.title}</p>
                      <p className="text-xs text-gray-500 mt-0.5">{epic.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {currentPlan.tasks?.length > 0 && (
              <div className="mb-4">
                <p className="text-xs uppercase tracking-wider text-gray-500 mb-2">Tasks</p>
                <div className="space-y-2">
                  {currentPlan.tasks.map((task, idx) => (
                    <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                      <p className="text-sm font-medium text-white">{task.title}</p>
                      <p className="text-xs text-gray-500 mt-0.5">{task.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {!executed && <button onClick={approve} className={btn}>Approve and execute</button>}
            {executed && <p className="text-sm text-green-400">Executed. Check your email for the summary.</p>}
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">History</h2>
          {goalsList.length > 0 ? (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {goalsList.map((g) => (
                <div key={g.id} className="bg-black border border-gray-800 rounded-xl p-3 flex justify-between items-center">
                  <div className="min-w-0">
                    <p className="text-sm text-white truncate">{g.goal}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{g.status}</p>
                  </div>
                  <button onClick={() => del(g.id)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition whitespace-nowrap ml-3">Delete</button>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No goals yet.</p>}
        </section>
      </div>
    </div>
  );
}
