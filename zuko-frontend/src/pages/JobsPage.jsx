import { useState } from 'react';
import api from '../api/client';

export default function JobsPage() {
  const [jobTitle, setJobTitle] = useState('');
  const [location, setLocation] = useState('Uganda');
  const [jobDesc, setJobDesc] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [roleName, setRoleName] = useState('');
  const [results, setResults] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [email, setEmail] = useState(null);
  const [coverLetter, setCoverLetter] = useState('');
  const [cvMessage, setCvMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";
  const label = "block text-xs text-gray-500 mb-1.5";

  const searchJobs = async () => {
    if (!jobTitle.trim()) return;
    setLoading(true); setError('');
    try {
      const res = await api.post('/jobs/search', { job_title: jobTitle, location });
      setResults(res.data);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const analyseFit = async () => {
    try {
      const res = await api.post('/jobs/analyse', { job_description: jobDesc, job_title: jobTitle });
      setAnalysis(res.data);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const extractEmail = async () => {
    try {
      const res = await api.post('/jobs/extract-email', { job_description: jobDesc, job_title: jobTitle });
      setEmail(res.data);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const generateCoverLetter = async () => {
    try {
      const res = await api.post('/jobs/cover-letter', { job_description: jobDesc, company_name: companyName, role_name: roleName });
      setCoverLetter(res.data.cover_letter);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const downloadCV = async () => {
    try {
      const response = await api.post('/jobs/cv',
        { job_title: jobTitle, job_description: jobDesc, company_name: companyName },
        { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'CV.docx');
      document.body.appendChild(link);
      link.click();
      link.remove();
      setCvMessage('CV downloaded.');
    } catch (err) { setCvMessage('Download failed: ' + (err.response?.data?.detail || err.message)); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Jobs</h1>
          <p className="text-sm text-gray-500">Search live listings and prepare applications</p>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Search listings</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-3">
            <input type="text" placeholder="Job title (e.g. python developer)" value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} className={inputCls} />
            <input type="text" placeholder="Location" value={location} onChange={(e) => setLocation(e.target.value)} className={inputCls} />
          </div>
          <button onClick={searchJobs} disabled={loading} className={btn}>{loading ? 'Searching...' : 'Search'}</button>

          {results && (
            <div className="mt-5">
              <p className="text-xs text-gray-500 mb-3">Found {results.count} listings from Remotive, Arbeitnow, Jobicy, Himalayas</p>
              <div className="space-y-2 max-h-[420px] overflow-y-auto">
                {results.jobs.map((job, idx) => (
                  <div key={idx} className="bg-black border border-gray-800 rounded-xl p-4">
                    <div className="flex justify-between items-start gap-3 mb-2">
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-white truncate">{job.title}</p>
                        <p className="text-xs text-gray-500 truncate">{job.company} · {job.location}</p>
                        {job.type && <p className="text-xs text-gray-600 mt-0.5">{job.type}</p>}
                      </div>
                      <span className="text-xs text-blue-400 bg-blue-950 border border-blue-900 rounded-lg px-2 py-0.5 whitespace-nowrap">{job.source}</span>
                    </div>
                    {job.url && <a href={job.url} target="_blank" rel="noopener noreferrer" className="text-xs text-blue-400 hover:text-blue-300 transition">Open listing →</a>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Job description</h2>
          <textarea placeholder="Paste a job description to analyse, extract email, and generate a cover letter" value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} className={`${inputCls} h-32 mb-4`} />
          <div className="flex flex-wrap gap-2">
            <button onClick={analyseFit} className={btn}>Analyse fit</button>
            <button onClick={extractEmail} className={btn}>Extract email</button>
          </div>

          {analysis && (
            <div className="mt-4 bg-black border border-gray-800 rounded-xl p-4">
              <p className="text-xs text-gray-500 mb-1">Score</p>
              <p className="text-2xl font-semibold text-blue-400 mb-2">{analysis.score}</p>
              <p className="text-sm text-gray-300 whitespace-pre-wrap">{analysis.analysis}</p>
            </div>
          )}

          {email && (
            <div className="mt-4 bg-black border border-gray-800 rounded-xl p-4">
              {email.found ? <p className="text-sm text-green-400">{email.email}</p> : <p className="text-sm text-gray-500">No email found in the description.</p>}
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Cover letter</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-3">
            <input type="text" placeholder="Company name" value={companyName} onChange={(e) => setCompanyName(e.target.value)} className={inputCls} />
            <input type="text" placeholder="Role name" value={roleName} onChange={(e) => setRoleName(e.target.value)} className={inputCls} />
          </div>
          <button onClick={generateCoverLetter} className={btn}>Generate cover letter</button>
          {coverLetter && <pre className="mt-4 bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-200 whitespace-pre-wrap font-sans">{coverLetter}</pre>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Generate CV</h2>
          <button onClick={downloadCV} className={btn}>Download CV</button>
          {cvMessage && <p className="mt-3 text-sm text-green-400">{cvMessage}</p>}
        </section>
      </div>
    </div>
  );
}
