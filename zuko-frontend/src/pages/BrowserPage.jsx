import { useState, useEffect } from 'react';
import api from '../api/client';

export default function BrowserPage() {
  const [running, setRunning] = useState(false);
  const [url, setUrl] = useState('');
  const [currentUrl, setCurrentUrl] = useState('');
  const [title, setTitle] = useState('');
  const [pageText, setPageText] = useState('');
  const [elements, setElements] = useState([]);
  const [pending, setPending] = useState(null);
  const [lastApp, setLastApp] = useState(null);
  const [screenshotPath, setScreenshotPath] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  // Job application form
  const [jobUrl, setJobUrl] = useState('');
  const [applicantName, setApplicantName] = useState('');
  const [applicantEmail, setApplicantEmail] = useState('');
  const [applicantPhone, setApplicantPhone] = useState('');
  const [cvPath, setCvPath] = useState('');
  const [appResult, setAppResult] = useState(null);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const btnSec = "text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition";

  const refreshStatus = async () => {
    try {
      const r = await api.get('/browser/status');
      setRunning(r.data.running);
      setCurrentUrl(r.data.url || '');
      setTitle(r.data.title || '');
      setPending(r.data.pending || null);
      if (r.data.last_application) setLastApp(r.data.last_application);
    } catch {}
  };

  useEffect(() => {
    refreshStatus();
    const t = setInterval(refreshStatus, 4000);
    return () => clearInterval(t);
  }, []);

  const start = async (headless = true) => {
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/browser/start', { headless });
      if (r.data.status === 'error') setMessage(r.data.message);
      else setMessage('Session started.');
      refreshStatus();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const stop = async () => {
    setLoading(true); setMessage('');
    try {
      await api.post('/browser/close');
      setMessage('Session closed.');
      setRunning(false); setPending(null); setPageText('');
      setElements([]); setScreenshotPath(''); setAppResult(null); setLastApp(null);
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const navigate = async () => {
    if (!url.trim()) return;
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/browser/navigate', { url });
      if (r.data.error) setMessage(r.data.error);
      else setMessage(`Navigated to ${r.data.title}`);
      refreshStatus();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const readPage = async () => {
    setLoading(true); setMessage('');
    try {
      const r = await api.get('/browser/page');
      if (r.data.error) { setMessage(r.data.error); return; }
      setPageText(r.data.text || '');
      setElements(r.data.elements || []);
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const takeScreenshot = async () => {
    setLoading(true); setMessage('');
    try {
      const r = await api.get('/browser/screenshot');
      if (r.data.error) setMessage(r.data.error);
      else setScreenshotPath(r.data.path.split('/').pop());
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const clickElement = async (selector) => {
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/browser/click', { selector });
      if (r.data.error) setMessage(r.data.error);
      else if (r.data.status === 'pending') { setMessage(r.data.message); refreshStatus(); }
      else setMessage(r.data.clicked);
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const confirmSubmit = async () => {
    if (!window.confirm('Execute the pending action? This is irreversible.')) return;
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/browser/confirm-submit');
      if (r.data.error) setMessage(r.data.error);
      else {
        setMessage('Submitted. Application status updated.');
        setPending(null);
        refreshStatus();
      }
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const cancelPending = async () => {
    setLoading(true); setMessage('');
    try {
      await api.post('/browser/cancel-pending');
      setMessage('Pending action cancelled.');
      setPending(null);
      refreshStatus();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const prepareApplication = async () => {
    if (!jobUrl.trim()) return;
    setLoading(true); setMessage(''); setAppResult(null);
    try {
      const info = {};
      if (applicantName) info["name"] = applicantName;
      if (applicantEmail) info["email"] = applicantEmail;
      if (applicantPhone) info["phone"] = applicantPhone;
      const r = await api.post('/browser/apply', {
        job_url: jobUrl, personal_info: info, cv_path: cvPath,
      });
      setAppResult(r.data);
      refreshStatus();
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const getScreenshotUrl = (p) => `http://localhost:8000/api/browser/screenshot/file/${p}`;

  const statusBanner = (s) => {
    if (s === 'pending_submit') return { bg: 'bg-green-950 border-green-900', text: 'text-green-400', label: 'Ready for approval' };
    if (s === 'submitted')      return { bg: 'bg-green-950 border-green-900', text: 'text-green-400', label: 'Submitted' };
    if (s === 'no_submit')      return { bg: 'bg-yellow-950 border-yellow-900', text: 'text-yellow-400', label: 'Form filled, no submit button found' };
    if (s === 'no_fields')      return { bg: 'bg-yellow-950 border-yellow-900', text: 'text-yellow-400', label: 'No matching fields found' };
    if (s === 'cancelled')      return { bg: 'bg-gray-900 border-gray-800', text: 'text-gray-400', label: 'Cancelled' };
    if (s === 'error')          return { bg: 'bg-red-950 border-red-900', text: 'text-red-400', label: 'Failed' };
    return { bg: 'bg-gray-900 border-gray-800', text: 'text-gray-400', label: 'Unknown' };
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Browser</h1>
            <p className="text-sm text-gray-500">Automate a real browser. Submit actions are held for approval.</p>
          </div>
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${running ? 'bg-green-500' : 'bg-gray-600'}`}></span>
            <span className={`text-xs ${running ? 'text-green-400' : 'text-gray-500'}`}>{running ? 'Running' : 'Stopped'}</span>
          </div>
        </div>

        {message && <div className="text-sm text-green-400 whitespace-pre-wrap">{message}</div>}

        {pending && (
          <section className="bg-red-950 border border-red-900 rounded-2xl p-5">
            <h2 className="text-sm uppercase tracking-wider text-red-400 mb-3">Pending action held for approval</h2>
            <p className="text-sm text-white mb-2">{pending.text || pending.description}</p>
            {pending.matched_keyword && (
              <p className="text-xs text-red-300 mb-3">Matched keyword: {pending.matched_keyword}</p>
            )}
            <div className="flex gap-2">
              <button onClick={confirmSubmit} disabled={loading} className="bg-red-600 hover:bg-red-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">
                Confirm and execute
              </button>
              <button onClick={cancelPending} disabled={loading} className={btnSec}>Cancel</button>
            </div>
          </section>
        )}

        {lastApp && lastApp.status !== 'none' && (
          <section className={`border rounded-2xl p-5 ${statusBanner(lastApp.status).bg}`}>
            <div className="flex items-center justify-between mb-3">
              <h2 className={`text-sm uppercase tracking-wider ${statusBanner(lastApp.status).text}`}>
                Last application: {statusBanner(lastApp.status).label}
              </h2>
              <span className="text-xs text-gray-500">{new Date(lastApp.started_at).toLocaleString()}</span>
            </div>
            {lastApp.url && <p className="text-xs text-gray-400 mb-2 truncate">URL: {lastApp.url}</p>}
            {lastApp.submitted_at && (
              <p className="text-xs text-green-400 mb-2">Submitted at {new Date(lastApp.submitted_at).toLocaleString()}</p>
            )}
            {lastApp.filled_fields?.length > 0 && (
              <p className="text-xs text-gray-400 mb-1">{lastApp.filled_fields.length} fields filled</p>
            )}
            {lastApp.attached_cv && (
              <p className="text-xs text-gray-400 mb-1">CV attached: {lastApp.attached_cv.split('/').pop()}</p>
            )}
            {lastApp.error && <p className="text-xs text-red-300 mt-2">{lastApp.error}</p>}
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Session</h2>
            <div className="flex gap-2">
              <button onClick={() => start(true)} disabled={running || loading} className={btn}>Start (headless)</button>
              <button onClick={() => start(false)} disabled={running || loading} className={btn}>Start (visible)</button>
              <button onClick={stop} disabled={!running || loading} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Stop</button>
            </div>
          </div>
          {running && (
            <div className="text-xs text-gray-400">
              <p><span className="text-gray-500">URL:</span> {currentUrl || 'about:blank'}</p>
              <p><span className="text-gray-500">Title:</span> {title || 'No page loaded'}</p>
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Navigate</h2>
          <div className="flex gap-2 mb-3">
            <input type="text" placeholder="https://example.com" value={url} onChange={(e) => setUrl(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && navigate()} className={inputCls} disabled={!running} />
            <button onClick={navigate} disabled={!running || loading} className={btn}>Go</button>
          </div>
          <div className="flex gap-2">
            <button onClick={readPage} disabled={!running || loading} className={btnSec}>Read page</button>
            <button onClick={takeScreenshot} disabled={!running || loading} className={btnSec}>Screenshot</button>
          </div>
        </section>

        {screenshotPath && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Screenshot</h2>
            <img src={getScreenshotUrl(screenshotPath)} alt="Page" className="max-w-full rounded-xl border border-gray-800" />
          </section>
        )}

        {elements.length > 0 && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Interactive elements</h2>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {elements.map((el, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3 flex justify-between items-start gap-3">
                  <div className="min-w-0">
                    <p className="text-xs text-blue-400">{el.tag}{el.type ? ` · ${el.type}` : ''}</p>
                    <p className="text-sm text-white truncate">{el.text || el.placeholder || el.name || el.id || el.href || '(no label)'}</p>
                    {el.name && <p className="text-xs text-gray-500 mt-0.5">name: {el.name}</p>}
                  </div>
                  {(el.tag === 'button' || el.type === 'submit') && el.selector ? (
                    <button onClick={() => clickElement(el.selector)} className={btnSec} disabled={!running || loading}>Click</button>
                  ) : null}
                </div>
              ))}
            </div>
          </section>
        )}

        {pageText && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Page content</h2>
            <pre className="bg-black border border-gray-800 rounded-xl p-4 text-xs text-gray-300 whitespace-pre-wrap max-h-96 overflow-y-auto">{pageText}</pre>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Prepare job application</h2>
          <p className="text-xs text-gray-500 mb-3">Fills the form and attaches the CV. The submit button is held for approval.</p>
          <input type="text" placeholder="Job posting URL" value={jobUrl} onChange={(e) => setJobUrl(e.target.value)} className={`${inputCls} mb-3`} />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
            <input type="text" placeholder="Full name" value={applicantName} onChange={(e) => setApplicantName(e.target.value)} className={inputCls} />
            <input type="email" placeholder="Email" value={applicantEmail} onChange={(e) => setApplicantEmail(e.target.value)} className={inputCls} />
            <input type="tel" placeholder="Phone" value={applicantPhone} onChange={(e) => setApplicantPhone(e.target.value)} className={inputCls} />
          </div>
          <input type="text" placeholder="CV file path (optional)" value={cvPath} onChange={(e) => setCvPath(e.target.value)} className={`${inputCls} mb-3`} />
          <button onClick={prepareApplication} disabled={!running || loading} className={btn}>Prepare application</button>

          {appResult && (
            <div className={`mt-5 border rounded-xl p-4 ${statusBanner(appResult.status).bg}`}>
              <div className="flex items-center justify-between mb-3">
                <p className={`text-sm font-medium ${statusBanner(appResult.status).text}`}>
                  {statusBanner(appResult.status).label}
                </p>
                <span className="text-xs text-gray-500">status: {appResult.status}</span>
              </div>

              {appResult.error && <p className="text-xs text-red-300 mb-2">{appResult.error}</p>}
              {appResult.url && <p className="text-xs text-gray-400 truncate mb-1">URL: {appResult.url}</p>}
              {appResult.title && <p className="text-xs text-gray-400 truncate mb-2">Title: {appResult.title}</p>}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs mb-3">
                <div>
                  <p className="text-gray-500 mb-1">Filled fields ({appResult.filled_fields?.length || 0})</p>
                  {appResult.filled_fields?.length > 0 ? (
                    <ul className="space-y-1">
                      {appResult.filled_fields.map((f, i) => (
                        <li key={i} className="text-gray-300 truncate">{f.field} = {f.value}</li>
                      ))}
                    </ul>
                  ) : <p className="text-gray-500">None</p>}
                </div>
                <div>
                  <p className="text-gray-500 mb-1">Skipped ({appResult.skipped_fields?.length || 0})</p>
                  {appResult.skipped_fields?.slice(0, 8).map((f, i) => (
                    <p key={i} className="text-gray-500 truncate">{f.field} — {f.reason}</p>
                  ))}
                </div>
              </div>

              {appResult.attached_cv && <p className="text-xs text-green-400 mb-1">CV attached: {appResult.attached_cv.split('/').pop()}</p>}
              {appResult.iframes_scanned !== undefined && <p className="text-xs text-gray-500 mb-1">Iframes scanned: {appResult.iframes_scanned}</p>}
              {appResult.submit_button && <p className="text-xs text-blue-300 mb-1">Submit button: {appResult.submit_button.text}</p>}

              {appResult.screenshot && (
                <div className="mt-3">
                  <p className="text-xs text-gray-500 mb-2">Page at time of preparation</p>
                  <img src={getScreenshotUrl(appResult.screenshot)} alt="Application" className="max-w-full rounded-lg border border-gray-800" />
                </div>
              )}

              {appResult.status === 'pending_submit' && (
                <div className="mt-4 flex gap-2">
                  <button onClick={confirmSubmit} disabled={loading} className="bg-red-600 hover:bg-red-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">
                    Confirm and submit
                  </button>
                  <button onClick={cancelPending} disabled={loading} className={btnSec}>Cancel</button>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
