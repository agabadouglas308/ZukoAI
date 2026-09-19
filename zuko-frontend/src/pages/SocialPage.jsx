import { useState } from 'react';
import api from '../api/client';

export default function SocialPage() {
  const [activeTab, setActiveTab] = useState('instagram');
  const [message, setMessage] = useState('');

  const [igTopic, setIgTopic] = useState('');
  const [igMood, setIgMood] = useState('happy');
  const [igImagePath, setIgImagePath] = useState('');
  const [tgTopic, setTgTopic] = useState('');
  const [tgPostType, setTgPostType] = useState('general');
  const [thTopic, setThTopic] = useState('');
  const [thStyle, setThStyle] = useState('casual');
  const [waTopic, setWaTopic] = useState('');
  const [waCategory, setWaCategory] = useState('general');
  const [liTopic, setLiTopic] = useState('');
  const [liTone, setLiTone] = useState('professional');
  const [ytTopic, setYtTopic] = useState('');
  const [ytType, setYtType] = useState('tutorial');
  const [scPlatform, setScPlatform] = useState('Instagram');
  const [scContent, setScContent] = useState('');
  const [scDate, setScDate] = useState('');
  const [scTime, setScTime] = useState('');
  const [scImage, setScImage] = useState('');
  const [analyticsStats, setAnalyticsStats] = useState(null);
  const [analyticsHistory, setAnalyticsHistory] = useState([]);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const call = async (fn) => {
    try { await fn(); } catch (err) { setMessage(`Error: ${err.response?.data?.detail || err.message}`); }
  };

  const postInstagram = () => call(async () => {
    await api.post('/social/instagram/post', { image_path: igImagePath, topic: igTopic, mood: igMood });
    setMessage('Instagram post sent.');
  });
  const postTelegram = () => call(async () => {
    await api.post('/social/telegram/post', { topic: tgTopic, post_type: tgPostType });
    setMessage('Telegram post sent.');
  });
  const postThreads = () => call(async () => {
    const res = await api.post('/social/threads/post', { topic: thTopic, style: thStyle });
    setMessage(res.data.message || 'Threads post prepared.');
  });
  const generateWhatsApp = () => call(async () => {
    await api.post('/social/whatsapp/status', { topic: waTopic, category: waCategory });
    setMessage('WhatsApp status generated.');
  });
  const generateLinkedIn = () => call(async () => {
    await api.post('/social/linkedin/post', { topic: liTopic, tone: liTone });
    setMessage('LinkedIn post generated.');
  });
  const generateYouTube = () => call(async () => {
    await api.post('/social/youtube/package', { topic: ytTopic, video_type: ytType });
    setMessage('YouTube package generated.');
  });
  const schedulePost = () => call(async () => {
    await api.post('/social/scheduler/schedule', { platform: scPlatform, content: scContent, schedule_date: scDate, schedule_time: scTime, image_path: scImage || null });
    setMessage('Post scheduled.');
  });
  const loadAnalytics = () => call(async () => {
    const s = await api.get('/social/analytics/instagram');
    setAnalyticsStats(s.data);
    const h = await api.get('/social/analytics/history');
    setAnalyticsHistory(h.data);
    setMessage('Analytics loaded.');
  });

  const tabs = ['instagram','telegram','threads','whatsapp','linkedin','youtube','scheduler','analytics'];
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Social</h1>
          <p className="text-sm text-gray-500">Post to multiple platforms</p>
        </div>

        <div className="flex flex-wrap gap-2">
          {tabs.map((t) => (
            <button key={t} onClick={() => setActiveTab(t)}
              className={`text-xs rounded-lg px-3 py-1.5 transition border ${activeTab === t ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-700 text-gray-400 hover:border-blue-500 hover:text-blue-400'}`}>
              {cap(t)}
            </button>
          ))}
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          {activeTab === 'instagram' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Instagram post</h2>
              <input type="text" placeholder="Image path" value={igImagePath} onChange={(e) => setIgImagePath(e.target.value)} className={`${inputCls} mb-3`} />
              <input type="text" placeholder="Topic" value={igTopic} onChange={(e) => setIgTopic(e.target.value)} className={`${inputCls} mb-3`} />
              <select value={igMood} onChange={(e) => setIgMood(e.target.value)} className={`${inputCls} mb-3`}>
                <option>happy</option><option>motivational</option><option>funny</option><option>serious</option><option>grateful</option>
              </select>
              <button onClick={postInstagram} className={btn}>Post</button>
            </>
          )}

          {activeTab === 'telegram' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Telegram post</h2>
              <input type="text" placeholder="Topic" value={tgTopic} onChange={(e) => setTgTopic(e.target.value)} className={`${inputCls} mb-3`} />
              <select value={tgPostType} onChange={(e) => setTgPostType(e.target.value)} className={`${inputCls} mb-3`}>
                <option value="general">General</option><option value="tech">Tech</option><option value="coding">Coding</option>
              </select>
              <button onClick={postTelegram} className={btn}>Post</button>
            </>
          )}

          {activeTab === 'threads' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Threads post</h2>
              <input type="text" placeholder="Topic" value={thTopic} onChange={(e) => setThTopic(e.target.value)} className={`${inputCls} mb-3`} />
              <select value={thStyle} onChange={(e) => setThStyle(e.target.value)} className={`${inputCls} mb-3`}>
                <option value="casual">Casual</option><option value="tech">Tech</option><option value="motivational">Motivational</option><option value="question">Question</option><option value="tip">Tip</option>
              </select>
              <button onClick={postThreads} className={btn}>Post</button>
            </>
          )}

          {activeTab === 'whatsapp' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">WhatsApp status</h2>
              <input type="text" placeholder="Topic" value={waTopic} onChange={(e) => setWaTopic(e.target.value)} className={`${inputCls} mb-3`} />
              <select value={waCategory} onChange={(e) => setWaCategory(e.target.value)} className={`${inputCls} mb-3`}>
                <option>general</option><option>motivational</option><option>tech</option><option>personal</option><option>funny</option>
              </select>
              <button onClick={generateWhatsApp} className={btn}>Generate</button>
            </>
          )}

          {activeTab === 'linkedin' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">LinkedIn post</h2>
              <input type="text" placeholder="Topic" value={liTopic} onChange={(e) => setLiTopic(e.target.value)} className={`${inputCls} mb-3`} />
              <select value={liTone} onChange={(e) => setLiTone(e.target.value)} className={`${inputCls} mb-3`}>
                <option>professional</option><option>storytelling</option><option>tips</option><option>motivational</option>
              </select>
              <button onClick={generateLinkedIn} className={btn}>Generate</button>
            </>
          )}

          {activeTab === 'youtube' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">YouTube package</h2>
              <input type="text" placeholder="Topic" value={ytTopic} onChange={(e) => setYtTopic(e.target.value)} className={`${inputCls} mb-3`} />
              <select value={ytType} onChange={(e) => setYtType(e.target.value)} className={`${inputCls} mb-3`}>
                <option>tutorial</option><option>shorts</option><option>vlog</option><option>review</option><option>tips</option>
              </select>
              <button onClick={generateYouTube} className={btn}>Generate</button>
            </>
          )}

          {activeTab === 'scheduler' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Schedule a post</h2>
              <select value={scPlatform} onChange={(e) => setScPlatform(e.target.value)} className={`${inputCls} mb-3`}>
                <option>Instagram</option><option>Telegram</option><option>LinkedIn</option><option>Threads</option>
              </select>
              <textarea placeholder="Content" value={scContent} onChange={(e) => setScContent(e.target.value)} className={`${inputCls} h-24 mb-3 resize-y`} />
              <div className="grid grid-cols-2 gap-3 mb-3">
                <input type="date" value={scDate} onChange={(e) => setScDate(e.target.value)} className={inputCls} />
                <input type="time" value={scTime} onChange={(e) => setScTime(e.target.value)} className={inputCls} />
              </div>
              <input type="text" placeholder="Image path (optional)" value={scImage} onChange={(e) => setScImage(e.target.value)} className={`${inputCls} mb-3`} />
              <button onClick={schedulePost} className={btn}>Schedule</button>
            </>
          )}

          {activeTab === 'analytics' && (
            <>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Instagram analytics</h2>
              <button onClick={loadAnalytics} className={btn}>Load</button>
              {analyticsStats && (
                <div className="mt-4 grid grid-cols-3 gap-3">
                  <div className="bg-black border border-gray-800 rounded-xl p-3"><p className="text-xs text-gray-500 mb-1">Followers</p><p className="text-lg text-white font-semibold">{analyticsStats.followers}</p></div>
                  <div className="bg-black border border-gray-800 rounded-xl p-3"><p className="text-xs text-gray-500 mb-1">Following</p><p className="text-lg text-white font-semibold">{analyticsStats.following}</p></div>
                  <div className="bg-black border border-gray-800 rounded-xl p-3"><p className="text-xs text-gray-500 mb-1">Posts</p><p className="text-lg text-white font-semibold">{analyticsStats.posts}</p></div>
                </div>
              )}
              {analyticsHistory.length > 0 && (
                <div className="mt-4 space-y-2 max-h-72 overflow-y-auto">
                  {analyticsHistory.map((item, idx) => (
                    <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3 text-xs flex justify-between">
                      <span className="text-gray-500">{item.timestamp}</span>
                      <span className="text-blue-400">{item.followers} followers</span>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
