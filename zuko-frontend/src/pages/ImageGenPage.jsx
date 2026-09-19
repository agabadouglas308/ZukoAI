import { useState, useEffect } from 'react';
import api from '../api/client';

export default function ImageGenPage() {
  const [prompt, setPrompt] = useState('');
  const [style, setStyle] = useState('realistic');
  const [height, setHeight] = useState(512);
  const [width, setWidth] = useState(512);
  const [imagePath, setImagePath] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [imageList, setImageList] = useState([]);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const fetchImageList = async () => {
    try { const r = await api.get('/image_gen/list'); setImageList(Array.isArray(r.data) ? r.data : []); } catch {}
  };

  useEffect(() => { fetchImageList(); }, []);

  const generate = async () => {
    if (!prompt.trim()) return;
    setLoading(true); setMessage('');
    try {
      const r = await api.post('/image_gen/generate', { prompt, style, height, width });
      if (r.data.success) { setImagePath(r.data.image_path); setMessage('Image generated.'); fetchImageList(); }
      else setMessage('Generation failed.');
    } catch (err) { setMessage(err.response?.data?.detail || err.message); }
    finally { setLoading(false); }
  };

  const downloadImage = async (filename) => {
    try {
      const response = await api.get(`/image_gen/download/${filename}`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url; link.setAttribute('download', filename);
      document.body.appendChild(link); link.click(); link.remove();
    } catch { setMessage('Download failed.'); }
  };

  const getDisplayUrl = (path) => {
    if (!path) return '';
    const filename = path.split('/').pop();
    return `http://localhost:8000/api/image_gen/download/${filename}`;
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Image Generator</h1>
          <p className="text-sm text-gray-500">Create images from text prompts</p>
        </div>

        {message && <div className="text-sm text-green-400">{message}</div>}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Prompt</h2>
          <input type="text" placeholder="Describe the image" value={prompt} onChange={(e) => setPrompt(e.target.value)} className={`${inputCls} mb-3`} />
          <select value={style} onChange={(e) => setStyle(e.target.value)} className={`${inputCls} mb-3`}>
            <option value="realistic">Realistic</option><option value="artistic">Artistic</option><option value="minimalist">Minimalist</option><option value="tech">Tech</option><option value="ugandan">Ugandan</option>
          </select>
          <div className="grid grid-cols-2 gap-3 mb-3">
            <input type="number" min="256" max="2048" value={width} onChange={(e) => setWidth(parseInt(e.target.value))} className={inputCls} placeholder="Width" />
            <input type="number" min="256" max="2048" value={height} onChange={(e) => setHeight(parseInt(e.target.value))} className={inputCls} placeholder="Height" />
          </div>
          <button onClick={generate} disabled={loading} className={btn}>{loading ? 'Generating...' : 'Generate'}</button>

          {imagePath && (
            <div className="mt-5">
              <img src={getDisplayUrl(imagePath)} alt="Generated" className="max-w-full rounded-xl border border-gray-800" />
            </div>
          )}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Library</h2>
            <button onClick={fetchImageList} className="text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition">Refresh</button>
          </div>
          {imageList.length > 0 ? (
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {imageList.map((file, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-3">
                  <p className="text-xs text-gray-500 truncate mb-2">{file.split('/').pop()}</p>
                  <button onClick={() => downloadImage(file.split('/').pop())} className="text-xs text-blue-400 hover:text-blue-300 transition">Download</button>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No images yet.</p>}
        </section>
      </div>
    </div>
  );
}
