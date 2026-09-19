import { useState } from 'react';
import api from '../api/client';

export default function LocalLanguagePage() {
  const [writeTopic, setWriteTopic] = useState('');
  const [writeLanguage, setWriteLanguage] = useState('Swahili');
  const [contentType, setContentType] = useState('social_media');
  const [tone, setTone] = useState('casual');
  const [writeResult, setWriteResult] = useState('');
  const [translateText, setTranslateText] = useState('');
  const [targetLanguage, setTargetLanguage] = useState('Luganda');
  const [translateResult, setTranslateResult] = useState('');
  const [multiTopic, setMultiTopic] = useState('');
  const [multiResult, setMultiResult] = useState([]);
  const [phrasesLanguage, setPhrasesLanguage] = useState('Swahili');
  const [phrases, setPhrases] = useState([]);
  const [error, setError] = useState('');

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const handleWrite = async () => {
    try {
      const res = await api.post('/local_language/write', { topic: writeTopic, language: writeLanguage, content_type: contentType, tone });
      setWriteResult(res.data.content);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const handleTranslate = async () => {
    try {
      const res = await api.post('/local_language/translate', { text: translateText, target_language: targetLanguage });
      setTranslateResult(res.data.translation);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const handleMultilingual = async () => {
    try {
      const res = await api.post('/local_language/multilingual', { topic: multiTopic });
      setMultiResult(res.data.posts || []);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const handlePhrases = async () => {
    try {
      const res = await api.get('/local_language/phrases', { params: { language: phrasesLanguage } });
      setPhrases(res.data.phrases || []);
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Local Language</h1>
          <p className="text-sm text-gray-500">Write and translate in African languages</p>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Write content</h2>
          <input type="text" placeholder="Topic" value={writeTopic} onChange={(e) => setWriteTopic(e.target.value)} className={`${inputCls} mb-3`} />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
            <select value={writeLanguage} onChange={(e) => setWriteLanguage(e.target.value)} className={inputCls}>
              <option>Swahili</option><option>Luganda</option><option>English</option>
            </select>
            <select value={contentType} onChange={(e) => setContentType(e.target.value)} className={inputCls}>
              <option value="social_media">Social media</option>
              <option value="blog">Blog</option>
              <option value="email">Email</option>
            </select>
            <select value={tone} onChange={(e) => setTone(e.target.value)} className={inputCls}>
              <option value="casual">Casual</option><option value="professional">Professional</option><option value="motivational">Motivational</option>
            </select>
          </div>
          <button onClick={handleWrite} className={btn}>Write</button>
          {writeResult && <pre className="mt-4 bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-200 whitespace-pre-wrap font-sans">{writeResult}</pre>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Translate</h2>
          <textarea placeholder="Text to translate" value={translateText} onChange={(e) => setTranslateText(e.target.value)} className={`${inputCls} h-24 mb-3 resize-y`} />
          <select value={targetLanguage} onChange={(e) => setTargetLanguage(e.target.value)} className={`${inputCls} mb-3`}>
            <option>Luganda</option><option>Swahili</option><option>English</option>
          </select>
          <button onClick={handleTranslate} className={btn}>Translate</button>
          {translateResult && <pre className="mt-4 bg-black border border-gray-800 rounded-xl p-4 text-sm text-gray-200 whitespace-pre-wrap font-sans">{translateResult}</pre>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Multilingual post</h2>
          <input type="text" placeholder="Topic" value={multiTopic} onChange={(e) => setMultiTopic(e.target.value)} className={`${inputCls} mb-3`} />
          <button onClick={handleMultilingual} className={btn}>Generate</button>
          {multiResult.length > 0 && (
            <div className="mt-4 space-y-3">
              {multiResult.map((item, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-4">
                  <p className="text-xs text-blue-400 mb-1">{item.language}</p>
                  <p className="text-sm text-gray-200 whitespace-pre-wrap">{item.content}</p>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Common phrases</h2>
          <select value={phrasesLanguage} onChange={(e) => setPhrasesLanguage(e.target.value)} className={`${inputCls} mb-3`}>
            <option>Swahili</option><option>Luganda</option>
          </select>
          <button onClick={handlePhrases} className={btn}>Load phrases</button>
          {phrases.length > 0 && (
            <div className="mt-4 space-y-2">
              {phrases.map((p, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                  <p className="text-xs text-gray-500">{p.english}</p>
                  <p className="text-sm text-white mt-0.5">{p.translation}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
