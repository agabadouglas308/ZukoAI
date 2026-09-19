import { useState, useEffect } from 'react';
import api from '../api/client';

export default function PhonePage() {
  const [contacts, setContacts] = useState([]);
  const [callLog, setCallLog] = useState([]);
  const [message, setMessage] = useState('');
  const [name, setName] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [relationship, setRelationship] = useState('');
  const [callNumber, setCallNumber] = useState('');
  const [callName, setCallName] = useState('');
  const [prepContact, setPrepContact] = useState('');
  const [prepPurpose, setPrepPurpose] = useState('');
  const [prepResult, setPrepResult] = useState('');

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const fetchContacts = async () => { try { const r = await api.get('/phone/contacts'); setContacts(Array.isArray(r.data) ? r.data : []); } catch {} };
  const fetchLog = async () => { try { const r = await api.get('/phone/log'); setCallLog(Array.isArray(r.data) ? r.data : []); } catch {} };
  useEffect(() => { fetchContacts(); fetchLog(); }, []);

  const addContact = async () => {
    if (!name || !phoneNumber) return;
    try { await api.post('/phone/contacts/add', { name, phone_number: phoneNumber, relationship }); setMessage('Contact added.'); setName(''); setPhoneNumber(''); setRelationship(''); fetchContacts(); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
  };
  const deleteContact = async (id) => { try { await api.delete(`/phone/contacts/${id}`); fetchContacts(); } catch {} };
  const makeCall = async () => {
    if (!callNumber) return;
    try { const r = await api.post('/phone/call', { phone_number: callNumber, contact_name: callName }); setMessage(r.data.message || 'Call initiated.'); fetchLog(); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
  };
  const prepare = async () => {
    if (!prepContact || !prepPurpose) return;
    try { const r = await api.post('/phone/prepare', { contact_name: prepContact, purpose: prepPurpose }); setPrepResult(r.data.message); }
    catch (err) { setMessage(err.response?.data?.detail || err.message); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Phone</h1>
          <p className="text-sm text-gray-500">Manage contacts and make calls</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Add contact</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
            <input type="text" placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} className={inputCls} />
            <input type="text" placeholder="Phone number" value={phoneNumber} onChange={(e) => setPhoneNumber(e.target.value)} className={inputCls} />
            <input type="text" placeholder="Relationship" value={relationship} onChange={(e) => setRelationship(e.target.value)} className={inputCls} />
          </div>
          <button onClick={addContact} className={btn}>Add</button>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Contacts</h2>
          {contacts.length > 0 ? (
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {contacts.map((c) => (
                <div key={c.id} className="bg-black border border-gray-800 rounded-xl p-3 flex justify-between items-center">
                  <div>
                    <p className="text-sm font-medium text-white">{c.name}</p>
                    <p className="text-xs text-gray-500">{c.phone_number}{c.relationship ? ` · ${c.relationship}` : ''}</p>
                  </div>
                  <button onClick={() => deleteContact(c.id)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Delete</button>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No contacts.</p>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Make a call</h2>
          <input type="text" placeholder="Phone number" value={callNumber} onChange={(e) => setCallNumber(e.target.value)} className={`${inputCls} mb-3`} />
          <input type="text" placeholder="Contact name (optional)" value={callName} onChange={(e) => setCallName(e.target.value)} className={`${inputCls} mb-3`} />
          <button onClick={makeCall} className={btn}>Call</button>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Prepare talking points</h2>
          <input type="text" placeholder="Contact name" value={prepContact} onChange={(e) => setPrepContact(e.target.value)} className={`${inputCls} mb-3`} />
          <textarea placeholder="Purpose" value={prepPurpose} onChange={(e) => setPrepPurpose(e.target.value)} className={`${inputCls} h-24 mb-3 resize-y`} />
          <button onClick={prepare} className={btn}>Generate</button>
          {prepResult && <pre className="mt-4 bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-200 whitespace-pre-wrap font-sans">{prepResult}</pre>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Call log</h2>
          {callLog.length > 0 ? (
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {callLog.map((log) => (
                <div key={log.id} className="bg-black border border-gray-800 rounded-xl p-3">
                  <p className="text-sm text-blue-400">{log.call_type} · {log.contact_name || log.phone_number}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{log.timestamp}</p>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No call history.</p>}
        </section>
      </div>
    </div>
  );
}
