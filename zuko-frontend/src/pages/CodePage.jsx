import { useState } from 'react';
import api from '../api/client';

export default function CodePage() {
  const [prompt, setPrompt] = useState('');
  const [language, setLanguage] = useState('Python');
  const [code, setCode] = useState('');
  const [verify, setVerify] = useState(true);
  const [attempts, setAttempts] = useState(0);
  const [verified, setVerified] = useState(null);
  const [tests, setTests] = useState('');
  const [testOutput, setTestOutput] = useState('');
  const [runOutput, setRunOutput] = useState('');
  const [explanation, setExplanation] = useState('');
  const [improvedCode, setImprovedCode] = useState('');
  const [improvementRequest, setImprovementRequest] = useState('');
  const [history, setHistory] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [showTests, setShowTests] = useState(false);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const codeCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-3 text-sm text-gray-200 placeholder-gray-600 outline-none transition font-mono resize-y";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const reset = () => {
    setError('');
    setAttempts(0);
    setVerified(null);
    setTests('');
    setTestOutput('');
    setRunOutput('');
    setExplanation('');
    setImprovedCode('');
  };

  const generateCode = async () => {
    if (!prompt.trim()) return;
    setLoading(true); reset();
    try {
      if (verify && language === 'Python') {
        const res = await api.post('/code/generate-verified', { prompt, language, max_attempts: 3 });
        setCode(res.data.code || '');
        setTests(res.data.tests || '');
        setTestOutput(res.data.test_output || '');
        setVerified(res.data.verified);
        setAttempts(res.data.attempts || 0);
      } else {
        const res = await api.post('/code/generate', { prompt, language });
        setCode(res.data.code || '');
      }
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const runCode = async () => {
    try {
      const res = await api.post('/code/run', { code });
      setRunOutput(res.data.output);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const explainCode = async () => {
    try {
      const res = await api.post('/code/explain', { code });
      setExplanation(res.data.explanation);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const improveCode = async () => {
    try {
      const res = await api.post('/code/improve', { code, improvement_request: improvementRequest });
      setImprovedCode(res.data.improved_code);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const fetchHistory = async () => {
    try {
      const res = await api.get('/code/history');
      setHistory(res.data.history || []);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Code</h1>
          <p className="text-sm text-gray-500">Generate verified code with automatic testing</p>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Generate</h2>
          <input type="text" placeholder="Describe what you want to build" value={prompt} onChange={(e) => setPrompt(e.target.value)} className={`${inputCls} mb-3`} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-3">
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className={inputCls}>
              <option>Python</option><option>JavaScript</option><option>Java</option><option>C++</option><option>HTML</option>
            </select>
            <label className="flex items-center gap-2 text-sm text-gray-300 select-none">
              <input type="checkbox" checked={verify} onChange={(e) => setVerify(e.target.checked)} disabled={language !== 'Python'} className="accent-blue-500" />
              Verify with auto tests {language !== 'Python' && <span className="text-xs text-gray-500">(Python only)</span>}
            </label>
          </div>
          <button onClick={generateCode} disabled={loading} className={btn}>{loading ? 'Generating...' : 'Generate'}</button>

          {verified !== null && (
            <div className={`mt-4 border rounded-xl p-3 text-sm ${verified ? 'border-green-900 bg-green-950 text-green-300' : 'border-yellow-900 bg-yellow-950 text-yellow-300'}`}>
              {verified ? `Verified in ${attempts} attempt${attempts > 1 ? 's' : ''}. Tests passed.` : `Unverified after ${attempts} attempt${attempts > 1 ? 's' : ''}. Latest code returned.`}
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Code</h2>
            {tests && (
              <button onClick={() => setShowTests(!showTests)} className={btnSec}>{showTests ? 'Hide tests' : 'Show tests'}</button>
            )}
          </div>
          <textarea value={code} onChange={(e) => setCode(e.target.value)} placeholder="Code appears here or paste your own" rows={12} className={`${codeCls} mb-3`} />
          <div className="flex flex-wrap gap-2">
            <button onClick={runCode} className={btn}>Run</button>
            <button onClick={explainCode} className={btn}>Explain</button>
          </div>

          {runOutput && (
            <div className="mt-4">
              <p className="text-xs text-gray-500 mb-1.5">Output</p>
              <pre className="bg-black border border-gray-800 rounded-xl p-4 text-xs text-green-300 font-mono whitespace-pre-wrap overflow-x-auto">{runOutput}</pre>
            </div>
          )}

          {explanation && (
            <div className="mt-4">
              <p className="text-xs text-gray-500 mb-1.5">Explanation</p>
              <pre className="bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-200 whitespace-pre-wrap font-sans">{explanation}</pre>
            </div>
          )}

          {showTests && tests && (
            <div className="mt-4">
              <p className="text-xs text-gray-500 mb-1.5">Generated tests</p>
              <pre className="bg-black border border-gray-800 rounded-xl p-4 text-xs text-blue-200 font-mono whitespace-pre-wrap overflow-x-auto">{tests}</pre>
            </div>
          )}

          {showTests && testOutput && (
            <div className="mt-4">
              <p className="text-xs text-gray-500 mb-1.5">Test output</p>
              <pre className="bg-black border border-gray-800 rounded-xl p-4 text-xs text-gray-300 font-mono whitespace-pre-wrap overflow-x-auto">{testOutput}</pre>
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Improve</h2>
          <input type="text" placeholder="What should change" value={improvementRequest} onChange={(e) => setImprovementRequest(e.target.value)} className={`${inputCls} mb-3`} />
          <button onClick={improveCode} className={btn}>Improve</button>
          {improvedCode && (
            <pre className="mt-4 bg-black border border-gray-800 rounded-xl p-4 text-xs text-blue-200 font-mono whitespace-pre-wrap overflow-x-auto">{improvedCode}</pre>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">History</h2>
            <button onClick={fetchHistory} className={btnSec}>Load</button>
          </div>
          {history.length > 0 ? (
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {history.map((item, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                  <p className="text-xs text-blue-400 mb-0.5">{item.language}</p>
                  <p className="text-sm text-gray-200">{item.prompt}</p>
                  <p className="text-xs text-gray-500 mt-1">{item.date_added}</p>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No history loaded.</p>}
        </section>
      </div>
    </div>
  );
}
