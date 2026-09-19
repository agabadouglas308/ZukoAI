import { useState, useEffect } from 'react';
import api from '../api/client';

export default function AlarmsPage() {
  const [alarms, setAlarms] = useState([]);
  const [label, setLabel] = useState('');
  const [message, setMessage] = useState('');
  const [alarmTime, setAlarmTime] = useState('');
  const [alarmType, setAlarmType] = useState('one_time');
  const [status, setStatus] = useState('');

  const fetchAlarms = async () => {
    try {
      const res = await api.get('/alarms');
      setAlarms(Array.isArray(res.data.alarms) ? res.data.alarms : []);
    } catch (err) {
      setStatus(`Error: ${err.response?.data?.detail || err.message}`);
    }
  };

  useEffect(() => { fetchAlarms(); }, []);

  const createAlarm = async () => {
    if (!label.trim() || !alarmTime) { setStatus('Fill in label and time.'); return; }
    try {
      await api.post('/alarms', { label, message, alarm_time: alarmTime, alarm_type: alarmType });
      setLabel(''); setMessage(''); setAlarmTime(''); setAlarmType('one_time');
      setStatus('Alarm created.');
      fetchAlarms();
    } catch (err) {
      setStatus(`Error: ${err.response?.data?.detail || err.message}`);
    }
  };

  const deleteAlarm = async (id) => {
    try {
      await api.delete(`/alarms/${id}`);
      fetchAlarms();
    } catch (err) {
      setStatus(`Error: ${err.response?.data?.detail || err.message}`);
    }
  };

  const inputCls = "w-full bg-gray-900 border border-gray-700 focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 outline-none transition";

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="mb-2">
          <h1 className="text-2xl font-semibold text-white mb-1">Alarms</h1>
          <p className="text-sm text-gray-500">Create and manage scheduled alarms</p>
        </div>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">New Alarm</h2>
          <label className="block text-xs text-gray-500 mb-1.5">Label</label>
          <input type="text" placeholder="e.g. Wake up" value={label} onChange={(e) => setLabel(e.target.value)} className={`${inputCls} mb-4`} />
          <label className="block text-xs text-gray-500 mb-1.5">Message</label>
          <input type="text" placeholder="Optional note" value={message} onChange={(e) => setMessage(e.target.value)} className={`${inputCls} mb-4`} />
          <div className="grid grid-cols-2 gap-3 mb-4">
            <div>
              <label className="block text-xs text-gray-500 mb-1.5">Time</label>
              <input type="datetime-local" value={alarmTime} onChange={(e) => setAlarmTime(e.target.value)} className={inputCls} />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1.5">Type</label>
              <select value={alarmType} onChange={(e) => setAlarmType(e.target.value)} className={inputCls}>
                <option value="one_time">One time</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
              </select>
            </div>
          </div>
          <button onClick={createAlarm} className="bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium rounded-xl px-5 py-2.5 transition">Create Alarm</button>
          {status && <div className="text-sm text-green-400 mt-3">{status}</div>}
        </section>

        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Scheduled</h2>
          {alarms.length > 0 ? (
            <div className="space-y-2">
              {alarms.map((alarm) => (
                <div key={alarm.id} className="bg-black border border-gray-800 rounded-xl p-4 flex justify-between items-center">
                  <div>
                    <p className="text-sm font-medium text-white">{alarm.label}</p>
                    <p className="text-xs text-gray-500 mt-1">{alarm.alarm_time} · {alarm.alarm_type}</p>
                  </div>
                  <button onClick={() => deleteAlarm(alarm.id)} className="text-xs text-red-400 hover:text-red-300 border border-red-900 hover:border-red-600 rounded-lg px-3 py-1.5 transition">Delete</button>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-gray-500">No alarms set.</p>}
        </section>
      </div>
    </div>
  );
}
