import { useState, useEffect } from 'react';
import api from '../api/client';

export default function WeatherPage() {
  const [current, setCurrent] = useState(null);
  const [forecast, setForecast] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchWeather = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/weather/current');
      if (res.data.status === 'ok') setCurrent(res.data);
      else setError(res.data.summary || 'Weather unavailable.');
    } catch (err) { setError(err.message); }
    try {
      const res = await api.get('/weather/forecast');
      setForecast(Array.isArray(res.data.forecast) ? res.data.forecast : []);
    } catch { /* ignore */ }
    setLoading(false);
  };

  useEffect(() => { fetchWeather(); }, []);

  return (
    <div className="p-6 pt-16">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-end justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-white mb-1">Weather</h1>
            <p className="text-sm text-gray-500">Live conditions and 3 day forecast</p>
          </div>
          <button onClick={fetchWeather} disabled={loading} className="text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 rounded-lg px-3 py-1.5 transition disabled:opacity-50">
            {loading ? 'Loading' : 'Refresh'}
          </button>
        </div>

        {error && <div className="text-sm text-red-400">{error}</div>}

        {current && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Current</h2>
            <div className="flex items-baseline gap-3 mb-6">
              <p className="text-5xl font-semibold text-white">{current.temp?.toFixed(0)}°</p>
              <p className="text-base text-gray-400">{current.description}</p>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div><p className="text-xs text-gray-500 mb-1">Feels like</p><p className="text-base text-white">{current.feels_like?.toFixed(0)}°</p></div>
              <div><p className="text-xs text-gray-500 mb-1">Humidity</p><p className="text-base text-white">{current.humidity}%</p></div>
              <div><p className="text-xs text-gray-500 mb-1">Wind</p><p className="text-base text-white">{current.wind} m/s</p></div>
              <div><p className="text-xs text-gray-500 mb-1">City</p><p className="text-base text-white">{current.city}</p></div>
            </div>
          </section>
        )}

        {forecast.length > 0 && (
          <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">Forecast</h2>
            <div className="space-y-2">
              {forecast.map((item, idx) => (
                <div key={idx} className="bg-black border border-gray-800 rounded-xl p-4 flex justify-between items-center">
                  <div>
                    <p className="text-sm font-medium text-white">{item.date}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{item.condition}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-blue-400">{item.high}°</p>
                    <p className="text-xs text-gray-500">{item.low}°</p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {!current && !error && !loading && <p className="text-sm text-gray-500">No weather data.</p>}
      </div>
    </div>
  );
}
