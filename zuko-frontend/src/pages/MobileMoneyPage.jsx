import { useState, useEffect } from 'react';
import api from '../api/client';

export default function MobileMoneyPage() {
  const [summary, setSummary] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [error, setError] = useState('');
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState('');

  const fetchData = async () => {
    try {
      const s = await api.get('/money/summary');
      if (s.data.status === 'ok') setSummary(s.data);
      const t = await api.get('/money/transactions');
      setTransactions(Array.isArray(t.data.transactions) ? t.data.transactions : []);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  useEffect(() => { fetchData(); }, []);

  const sync = async () => {
    setSyncing(true); setSyncMessage('');
    try {
      const res = await api.post('/money/sync');
      setSyncMessage(`Synced ${res.data.new_transactions} new transactions.`);
      fetchData();
    } catch (err) { setSyncMessage(`Sync failed: ${err.response?.data?.detail || err.message}`); }
    finally { setSyncing(false); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Mobile Money</h1>
          <p className="text-sm text-gray-500">Track incoming and outgoing transactions</p>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}

        {summary && (
          <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
              <p className="text-xs text-gray-500 mb-1">Received</p>
              <p className="text-xl font-semibold text-white">UGX {(summary.total_received || 0).toLocaleString()}</p>
            </div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
              <p className="text-xs text-gray-500 mb-1">Sent</p>
              <p className="text-xl font-semibold text-white">UGX {(summary.total_sent || 0).toLocaleString()}</p>
            </div>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
              <p className="text-xs text-gray-500 mb-1">Transactions</p>
              <p className="text-xl font-semibold text-white">{summary.total || 0}</p>
            </div>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Sync from Gmail</h2>
            <button onClick={sync} disabled={syncing} className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">
              {syncing ? 'Syncing...' : 'Sync now'}
            </button>
          </div>
          {syncMessage && <p className="text-sm text-green-400">{syncMessage}</p>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Recent transactions</h2>
          {transactions.length > 0 ? (
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {transactions.map((txn) => (
                <div key={txn.id} className="bg-black border border-gray-800 rounded-xl p-4 flex justify-between items-start">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-white mb-0.5">{txn.type}</p>
                    <p className="text-xs text-gray-500 truncate">{txn.timestamp}</p>
                    {txn.sender && <p className="text-xs text-gray-500 truncate">From: {txn.sender}</p>}
                    {txn.recipient && <p className="text-xs text-gray-500 truncate">To: {txn.recipient}</p>}
                  </div>
                  <p className="text-sm text-blue-400 whitespace-nowrap ml-3">UGX {(txn.amount || 0).toLocaleString()}</p>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No transactions found.</p>}
        </section>
      </div>
    </div>
  );
}
