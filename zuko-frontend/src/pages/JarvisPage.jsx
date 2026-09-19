import { useState } from 'react';
import api from '../api/client';

export default function JarvisPage() {
  const [activated, setActivated] = useState(false);
  const [role, setRole] = useState('');
  const [permissions, setPermissions] = useState(null);
  const [keyInput, setKeyInput] = useState('');
  const [message, setMessage] = useState('');

  const [newRole, setNewRole] = useState('member');
  const [newLabel, setNewLabel] = useState('');
  const [newKey, setNewKey] = useState('');

  const [keys, setKeys] = useState([]);
  const [listKey, setListKey] = useState('');

  const [auditLog, setAuditLog] = useState([]);
  const [auditKey, setAuditKey] = useState('');

  const [command, setCommand] = useState('');
  const [commandResult, setCommandResult] = useState('');

  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('member');
  const [inviteExpire, setInviteExpire] = useState(7);
  const [inviteResult, setInviteResult] = useState('');
  const [redeemCode, setRedeemCode] = useState('');
  const [redeemResult, setRedeemResult] = useState('');

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-300 border border-gray-700 hover:border-blue-500 hover:text-blue-400 rounded-lg px-4 py-2 transition";

  const activate = async () => {
    try {
      const res = await api.post('/jarvis/activate', { key: keyInput });
      setActivated(true);
      setRole(res.data.role);
      setPermissions(res.data.permissions);
      localStorage.setItem('zuko_role', res.data.role);
      setMessage('Jarvis activated.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const deactivate = () => {
    setActivated(false); setRole(''); setPermissions(null); setKeyInput(''); setMessage('Deactivated.');
    localStorage.removeItem('zuko_role');
  };

  const createKey = async () => {
    try {
      const res = await api.post('/jarvis/keys/create', { key: keyInput, role: newRole, label: newLabel });
      setNewKey(res.data.key);
      setMessage(`Key created for role ${res.data.role}. Copy now.`);
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const listKeys = async () => {
    try {
      const res = await api.get('/jarvis/keys', { params: { admin_key: listKey || keyInput } });
      setKeys(res.data);
      setMessage('Keys loaded.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const forceRevoke = async (keyId) => {
    try {
      await api.delete(`/jarvis/keys/${keyId}`, { params: { admin_key: listKey || keyInput } });
      setMessage('Key revoked.'); listKeys();
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const fetchAudit = async () => {
    try {
      const res = await api.get('/jarvis/audit', { params: { key: auditKey || keyInput, limit: 20 } });
      setAuditLog(res.data);
      setMessage('Audit log loaded.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const executeCommand = async () => {
    try {
      const res = await api.post('/jarvis/command', { key: keyInput, command });
      setCommandResult(res.data.response);
      setMessage('Command executed.');
    } catch (err) { setCommandResult(err.response?.data?.detail || err.message); }
  };

  const createInvite = async () => {
    try {
      const res = await api.post('/jarvis/invites',
        { email: inviteEmail, role: inviteRole, expires_in_days: inviteExpire },
        { headers: { 'X-Jarvis-Key': keyInput } });
      setInviteResult(`Code: ${res.data.invite_code} · email sent: ${res.data.email_sent}`);
      setInviteEmail('');
      setMessage('Invite created.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const redeemInvite = async () => {
    try {
      const res = await api.post('/jarvis/invites/redeem', { invite_code: redeemCode });
      setRedeemResult(`Key: ${res.data.key}\nRole: ${res.data.role}`);
      setRedeemCode('');
      setMessage('Invite redeemed.');
    } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  if (!activated) {
    return (
      <div className="p-6 pt-16">
        <div className="max-w-md mx-auto space-y-6">
          <div className="mb-2">
            <h1 className="text-2xl font-semibold text-white mb-1">Jarvis</h1>
            <p className="text-sm text-gray-500">Privileged access required</p>
          </div>
          {message && <div className="text-sm text-green-400">{message}</div>}

          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Activate</h2>
            <label className="block text-xs text-gray-500 mb-1.5">Access key</label>
            <input type="password" placeholder="Enter your key" value={keyInput} onChange={(e) => setKeyInput(e.target.value)} className={`${inputCls} mb-4`} />
            <button onClick={activate} className={`${btn} w-full`}>Activate</button>
          </section>

          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Redeem invite</h2>
            <label className="block text-xs text-gray-500 mb-1.5">Invite code</label>
            <div className="flex gap-2">
              <input type="text" placeholder="Enter code" value={redeemCode} onChange={(e) => setRedeemCode(e.target.value)} className={inputCls} />
              <button onClick={redeemInvite} className="bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 transition whitespace-nowrap">Redeem</button>
            </div>
            {redeemResult && <pre className="mt-3 bg-black border border-gray-800 rounded-xl p-3 text-xs text-yellow-300 whitespace-pre-wrap break-all">{redeemResult}</pre>}
          </section>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-end justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Jarvis</h1>
            <p className="text-sm text-gray-500">Active as <span className="text-blue-400">{role}</span></p>
          </div>
          <button onClick={deactivate} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Deactivate</button>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        {permissions && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-4">
            <div className="flex flex-wrap gap-2">
              {Object.entries(permissions).map(([p, v]) => (
                <span key={p} className={`text-xs px-2 py-1 rounded-lg border ${v ? 'border-green-800 text-green-400 bg-green-950' : 'border-gray-800 text-gray-500'}`}>{p}: {v ? 'yes' : 'no'}</span>
              ))}
            </div>
          </section>
        )}

        {permissions?.create_keys && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Create key</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
              <select value={newRole} onChange={(e) => setNewRole(e.target.value)} className={inputCls}>
                <option value="admin">Admin</option><option value="member">Member</option><option value="user">User</option>
              </select>
              <input type="text" placeholder="Label" value={newLabel} onChange={(e) => setNewLabel(e.target.value)} className={`${inputCls} md:col-span-2`} />
            </div>
            <button onClick={createKey} className={btn}>Generate key</button>
            {newKey && <pre className="mt-3 bg-black border border-gray-800 rounded-xl p-3 text-xs text-yellow-300 break-all whitespace-pre-wrap">{newKey}</pre>}
          </section>
        )}

        {permissions?.create_keys && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Send invite</h2>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 mb-3">
              <input type="email" placeholder="Email" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} className={`${inputCls} md:col-span-2`} />
              <select value={inviteRole} onChange={(e) => setInviteRole(e.target.value)} className={inputCls}>
                <option value="admin">Admin</option><option value="member">Member</option><option value="user">User</option>
              </select>
              <input type="number" min="1" max="30" value={inviteExpire} onChange={(e) => setInviteExpire(parseInt(e.target.value))} className={inputCls} />
            </div>
            <button onClick={createInvite} className={btn}>Send invite</button>
            {inviteResult && <p className="mt-3 text-xs text-yellow-300 break-all">{inviteResult}</p>}
          </section>
        )}

        {permissions?.view_audit && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Keys</h2>
            <div className="flex gap-2 mb-3">
              <input type="password" placeholder="Admin key (optional)" value={listKey} onChange={(e) => setListKey(e.target.value)} className={inputCls} />
              <button onClick={listKeys} className="bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 transition whitespace-nowrap">Load</button>
            </div>
            {keys.length > 0 && (
              <div className="space-y-2 mt-3">
                {keys.map((k) => (
                  <div key={k.id} className="bg-black border border-gray-800 rounded-xl p-3 flex justify-between items-center">
                    <div>
                      <p className="text-sm text-blue-400">{k.role}</p>
                      <p className="text-xs text-gray-500">{k.label || 'No label'} · active: {k.is_active ? 'yes' : 'no'}</p>
                    </div>
                    <button onClick={() => forceRevoke(k.id)} disabled={!k.is_active} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 disabled:opacity-40 transition">Revoke</button>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {permissions?.view_audit && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Audit log</h2>
            <div className="flex gap-2 mb-3">
              <input type="password" placeholder="Audit key (optional)" value={auditKey} onChange={(e) => setAuditKey(e.target.value)} className={inputCls} />
              <button onClick={fetchAudit} className="bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 transition whitespace-nowrap">Load</button>
            </div>
            {auditLog.length > 0 && (
              <div className="space-y-2 max-h-72 overflow-y-auto">
                {auditLog.map((log, idx) => (
                  <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3 text-xs">
                    <p className="text-gray-500">{log.timestamp}</p>
                    <p className="text-blue-400">{log.role} · {log.action}</p>
                    <p className="text-gray-300">{log.detail}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {permissions?.execute_commands && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Privileged command</h2>
            <div className="flex gap-2">
              <input type="text" placeholder="Enter command" value={command} onChange={(e) => setCommand(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && executeCommand()} className={inputCls} />
              <button onClick={executeCommand} className="bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 transition whitespace-nowrap">Execute</button>
            </div>
            {commandResult && <div className="mt-3 bg-black border border-gray-800 rounded-xl p-3 text-sm text-gray-200">{commandResult}</div>}
          </section>
        )}
      </div>
    </div>
  );
}
