import { useState, useEffect } from 'react';
import api from '../api/client';

export default function CalendarPage() {
  const [events, setEvents] = useState([]);
  const [summary, setSummary] = useState('');
  const [countdown, setCountdown] = useState(null);
  const [error, setError] = useState('');

  const [title, setTitle] = useState('');
  const [date, setDate] = useState('');
  const [startTime, setStartTime] = useState('');
  const [endTime, setEndTime] = useState('');
  const [description, setDescription] = useState('');
  const [reminderMinutes, setReminderMinutes] = useState(30);
  const [subject, setSubject] = useState('');
  const [durationHours, setDurationHours] = useState(2);

  const inputCls = "w-full bg-black border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";
  const btn = "bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition";

  const fetchUpcoming = async (days = 7) => {
    try {
      const res = await api.get('/calendar/upcoming', { params: { days } });
      setEvents(res.data.events || []);
      setSummary(res.data.summary || '');
      setError('');
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const fetchCountdown = async () => {
    try {
      const res = await api.get('/calendar/year-countdown');
      setCountdown(res.data);
    } catch { /* ignore */ }
  };

  useEffect(() => { fetchUpcoming(); fetchCountdown(); }, []);

  const createEvent = async () => {
    try {
      const res = await api.post('/calendar/create', { title, date, start_time: startTime, end_time: endTime, description, reminder_minutes: reminderMinutes });
      if (res.data.status === 'error') setError(res.data.detail);
      else { setError(''); setTitle(''); setDate(''); setStartTime(''); setEndTime(''); setDescription(''); fetchUpcoming(); }
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const scheduleStudy = async () => {
    try {
      const res = await api.post('/calendar/study-session', { subject, date, start_time: startTime, duration_hours: durationHours });
      if (res.data.status === 'error') setError(res.data.detail);
      else { setError(''); setSubject(''); fetchUpcoming(); }
    } catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  const deleteEvent = async (eventId) => {
    try { await api.delete(`/calendar/${eventId}`); fetchUpcoming(); }
    catch (err) { setError(err.response?.data?.detail || err.message); }
  };

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Calendar</h1>
          <p className="text-sm text-gray-500">Schedule events and study sessions</p>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}

        {countdown && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <p className="text-xs uppercase tracking-wider text-gray-500 mb-2">Year countdown</p>
            <p className="text-4xl font-semibold text-white">{countdown.days_left}<span className="text-base text-gray-500 ml-2">days left</span></p>
            <p className="text-xs text-gray-500 mt-1">Until {countdown.target_date}</p>
          </section>
        )}

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm uppercase tracking-wider text-gray-500">Upcoming</h2>
            <button onClick={() => fetchUpcoming()} className="text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition">Refresh</button>
          </div>
          {summary && <p className="text-xs text-gray-500 mb-3">{summary}</p>}
          {events.length > 0 ? (
            <div className="space-y-2">
              {events.map((event) => (
                <div key={event.id} className="bg-black border border-gray-800 rounded-xl p-4 flex justify-between items-center">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-white truncate">{event.title}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{event.start}</p>
                  </div>
                  <button onClick={() => deleteEvent(event.id)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition whitespace-nowrap ml-3">Delete</button>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No events scheduled.</p>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Create event</h2>
          <input type="text" placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} className={`${inputCls} mb-3`} />
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className={`${inputCls} mb-3`} />
          <div className="grid grid-cols-2 gap-3 mb-3">
            <input type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} className={inputCls} />
            <input type="time" value={endTime} onChange={(e) => setEndTime(e.target.value)} className={inputCls} />
          </div>
          <input type="text" placeholder="Description (optional)" value={description} onChange={(e) => setDescription(e.target.value)} className={`${inputCls} mb-3`} />
          <input type="number" placeholder="Reminder minutes" value={reminderMinutes} onChange={(e) => setReminderMinutes(parseInt(e.target.value))} className={`${inputCls} mb-3`} />
          <button onClick={createEvent} className={btn}>Create event</button>
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Study session</h2>
          <input type="text" placeholder="Subject" value={subject} onChange={(e) => setSubject(e.target.value)} className={`${inputCls} mb-3`} />
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className={`${inputCls} mb-3`} />
          <input type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} className={`${inputCls} mb-3`} />
          <input type="number" placeholder="Duration (hours)" value={durationHours} onChange={(e) => setDurationHours(parseInt(e.target.value))} className={`${inputCls} mb-3`} />
          <button onClick={scheduleStudy} className={btn}>Schedule</button>
        </section>
      </div>
    </div>
  );
}
