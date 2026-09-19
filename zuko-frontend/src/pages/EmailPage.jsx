import { useState } from 'react';
import api from '../api/client';

export default function EmailPage() {
  const [topic, setTopic] = useState('');
  const [tone, setTone] = useState('professional');
  const [toAddress, setToAddress] = useState('');
  const [subject, setSubject] = useState('');
  const [result, setResult] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const draftEmail = async () => {
    if (!topic.trim()) return;
    setLoading(true);
    setMessage('');
    try {
      const res = await api.post('/email/draft', { topic, tone });
      setResult(res.data.body);
      setMessage('Draft generated.');
    } catch (err) {
      setMessage(`Error: ${err.response?.data?.detail || err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const sendEmail = async () => {
    if (!toAddress.trim() || !topic.trim()) return;
    setLoading(true);
    setMessage('');
    try {
      const res = await api.post('/email/send', { to_address: toAddress, subject, topic, tone });
      setResult(res.data.body);
      setMessage(`Email sent to ${res.data.sent_to}.`);
    } catch (err) {
      setMessage(`Error: ${err.response?.data?.detail || err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const inputCls = "w-full bg-gray-900 border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Email</h1>
          <p className="text-sm text-gray-500">Draft and send emails with AI assistance</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Draft</h2>
          <label className="block text-xs text-gray-500 mb-1.5">Topic</label>
          <input type="text" placeholder="What is this email about?" value={topic} onChange={(e) => setTopic(e.target.value)} className={`${inputCls} mb-4`} />
          <label className="block text-xs text-gray-500 mb-1.5">Tone</label>
          <select value={tone} onChange={(e) => setTone(e.target.value)} className={`${inputCls} mb-4`}>
            <option value="professional">Professional</option>
            <option value="casual">Casual</option>
            <option value="friendly">Friendly</option>
            <option value="formal">Formal</option>
          </select>
          <button onClick={draftEmail} disabled={loading} className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">
            {loading ? 'Generating...' : 'Generate Draft'}
          </button>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Send</h2>
          <label className="block text-xs text-gray-500 mb-1.5">Recipient</label>
          <input type="email" placeholder="recipient@example.com" value={toAddress} onChange={(e) => setToAddress(e.target.value)} className={`${inputCls} mb-4`} />
          <label className="block text-xs text-gray-500 mb-1.5">Subject</label>
          <input type="text" placeholder="Email subject" value={subject} onChange={(e) => setSubject(e.target.value)} className={`${inputCls} mb-4`} />
          <label className="block text-xs text-gray-500 mb-1.5">Topic</label>
          <input type="text" placeholder="What is this email about?" value={topic} onChange={(e) => setTopic(e.target.value)} className={`${inputCls} mb-4`} />
          <label className="block text-xs text-gray-500 mb-1.5">Tone</label>
          <select value={tone} onChange={(e) => setTone(e.target.value)} className={`${inputCls} mb-4`}>
            <option value="professional">Professional</option>
            <option value="casual">Casual</option>
            <option value="friendly">Friendly</option>
            <option value="formal">Formal</option>
          </select>
          <button onClick={sendEmail} disabled={loading} className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">
            {loading ? 'Sending...' : 'Send Email'}
          </button>
        </section>

        {result && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-3">Preview</h2>
            <pre className="whitespace-pre-wrap text-sm text-gray-200 font-sans">{result}</pre>
          </section>
        )}
      </div>
    </div>
  );
}
