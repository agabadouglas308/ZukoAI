import { useState, useRef, useEffect } from 'react';
import api from '../api/client';

export default function CommandPage() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [copiedIndex, setCopiedIndex] = useState(null);

  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);
  const messagesEndRef = useRef(null);

  const role = localStorage.getItem('zuko_role') || 'member';

  // Auto-scroll to newest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Focus the input on mount and when returning to the page
  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  // Global shortcut: Ctrl+L clears conversation, Ctrl+K focuses input
  useEffect(() => {
    const onKey = (e) => {
      if (e.ctrlKey && e.key.toLowerCase() === 'l') {
        e.preventDefault();
        if (window.confirm('Clear the conversation?')) setMessages([]);
      }
      if (e.ctrlKey && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        textareaRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const autoResize = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 140) + 'px';
  };

  const send = async () => {
    if (!input.trim() && selectedFiles.length === 0) return;

    const userText = input.trim();
    const filesToSend = selectedFiles;
    const commandForBackend = userText || (filesToSend.length > 0 ? 'Process the attached files' : '');
    const filesList = filesToSend.map((f) => f.name).join(', ');
    const display = filesList ? `${commandForBackend}\nAttached: ${filesList}` : commandForBackend;

    setInput('');
    setSelectedFiles([]);
    if (textareaRef.current) textareaRef.current.style.height = 'auto';

    setMessages((prev) => [...prev, { role: 'user', content: display, ts: Date.now() }]);
    setLoading(true);

    try {
      let response;
      if (filesToSend.length > 0) {
        const formData = new FormData();
        formData.append('command', commandForBackend);
        formData.append('role', role);
        filesToSend.forEach((f) => formData.append('files', f));
        response = await api.post('/command/upload', formData, { timeout: 120000 });
      } else {
        response = await api.post('/command', { command: commandForBackend, role }, { timeout: 120000 });
      }

      const result = response.data.response || 'No response';
      const feature = response.data.feature || 'general';
      setMessages((prev) => [...prev, { role: 'assistant', content: result, feature, ts: Date.now() }]);
    } catch (error) {
      let msg = error.message;
      if (error.response?.data?.detail) {
        msg = typeof error.response.data.detail === 'string'
          ? error.response.data.detail
          : JSON.stringify(error.response.data.detail);
      }
      setMessages((prev) => [...prev, { role: 'assistant', content: `Error: ${msg}`, ts: Date.now() }]);
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelect = (e) => {
    const files = Array.from(e.target.files);
    setSelectedFiles((prev) => [...prev, ...files]);
    e.target.value = '';
  };

  const removeFile = (i) => setSelectedFiles((prev) => prev.filter((_, idx) => idx !== i));

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  const copyMessage = async (text, idx) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIndex(idx);
      setTimeout(() => setCopiedIndex(null), 1500);
    } catch {}
  };

  const clearChat = () => {
    if (messages.length && window.confirm('Clear the conversation?')) setMessages([]);
  };

  const formatTime = (ts) => new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  return (
    <div className="flex flex-col h-full">
      {/* Top bar */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-gray-800 bg-black">
        <div className="flex items-center gap-3">
          <span className="text-sm text-gray-400">
            {messages.length === 0 ? 'New conversation' : `${Math.ceil(messages.length / 2)} exchanges`}
          </span>
          <span className="text-xs text-gray-600">Role: {role}</span>
        </div>
        <button
          onClick={clearChat}
          disabled={messages.length === 0}
          className="text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded px-3 py-1 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          Clear
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="flex flex-col gap-6 max-w-3xl mx-auto">
          {messages.length === 0 && !loading && (
            <div className="text-center py-16">
              <p className="text-2xl font-semibold text-white mb-2">Zuko is ready</p>
              <p className="text-gray-500 mb-6">Ask anything or attach a file to get started</p>
              <div className="flex flex-wrap justify-center gap-2">
                {[
                  'What is the weather today?',
                  'Draft an email to my team',
                  'Write a Python sort function',
                  'Summarize my recent memory',
                ].map((s) => (
                  <button
                    key={s}
                    onClick={() => { setInput(s); textareaRef.current?.focus(); }}
                    className="text-xs text-gray-300 border border-gray-700 hover:border-blue-500 hover:text-blue-400 rounded-full px-3 py-1 transition"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, idx) => (
            <div key={idx} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs text-gray-500">
                  {msg.role === 'user' ? 'You' : 'Zuko'}
                </span>
                {msg.feature && (
                  <span className="text-xs text-blue-400 bg-blue-950 px-2 py-0.5 rounded">
                    {msg.feature}
                  </span>
                )}
                <span className="text-xs text-gray-600">{formatTime(msg.ts)}</span>
              </div>

              <div
                className={`relative max-w-[85%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap break-words ${
                  msg.role === 'user'
                    ? 'bg-blue-600 text-white rounded-br-sm'
                    : 'bg-gray-800 text-gray-100 rounded-bl-sm'
                }`}
              >
                {msg.content}
              </div>

              {msg.role === 'assistant' && (
                <button
                  onClick={() => copyMessage(msg.content, idx)}
                  className="text-xs text-gray-500 hover:text-blue-400 mt-1 transition"
                >
                  {copiedIndex === idx ? 'Copied' : 'Copy'}
                </button>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex flex-col items-start">
              <span className="text-xs text-gray-500 mb-1">Zuko</span>
              <div className="bg-gray-800 rounded-2xl rounded-bl-sm px-4 py-3">
                <div className="flex space-x-1">
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input area */}
      <div className="border-t border-gray-800 bg-black">
        <div className="max-w-3xl mx-auto px-4 py-4">
          {selectedFiles.length > 0 && (
            <div className="flex flex-wrap gap-2 mb-3">
              {selectedFiles.map((file, idx) => (
                <div key={idx} className="flex items-center bg-gray-800 border border-gray-700 rounded-full px-3 py-1 text-xs">
                  <span className="text-gray-200 truncate max-w-[160px]">{file.name}</span>
                  <button
                    onClick={() => removeFile(idx)}
                    className="ml-2 text-gray-500 hover:text-red-400"
                    aria-label="Remove file"
                  >
                    x
                  </button>
                </div>
              ))}
            </div>
          )}

          <div className="flex items-end gap-2 bg-gray-900 border border-gray-700 focus-within:border-blue-500 rounded-2xl px-3 py-2 transition">
            <button
              onClick={() => fileInputRef.current.click()}
              className="text-gray-500 hover:text-blue-400 transition p-1"
              title="Attach file"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.414 6.586a6 6 0 108.484 8.484l5.586-5.586" />
              </svg>
            </button>
            <input type="file" ref={fileInputRef} multiple onChange={handleFileSelect} className="hidden" />

            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => { setInput(e.target.value); autoResize(); }}
              onKeyDown={handleKeyDown}
              rows={1}
              placeholder="Type a message. Enter to send, Shift+Enter for new line."
              className="flex-1 bg-transparent text-white placeholder-gray-500 text-sm resize-none outline-none max-h-[140px] py-1"
            />

            <button
              onClick={send}
              disabled={loading || (!input.trim() && selectedFiles.length === 0)}
              className="bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed text-white rounded-full p-2 transition"
              title="Send"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
              </svg>
            </button>
          </div>

          <div className="flex justify-between items-center mt-2 px-1">
            <span className="text-xs text-gray-600">Ctrl+K focus · Ctrl+L clear</span>
            <span className="text-xs text-gray-600">{input.length} chars</span>
          </div>
        </div>
      </div>
    </div>
  );
}
