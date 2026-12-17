import React, { useEffect, useState } from 'react';
import {
  CloudRain,
  CloudSun,
  Droplets,
  MapPin,
  RefreshCw,
  Thermometer,
  Wind,
  X,
} from 'lucide-react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getErrorMessage } from '../services/api';
import { useI18n } from '../hooks/useI18n';
import type { Farm } from './FarmsPage';

interface WeatherData {
  location_name: string;
  current: {
    temperature_c: number;
    humidity_pct: number;
    precipitation_mm: number;
    wind_speed_kmh: number;
    condition: string;
    rain_forecast_24h_mm: number | null;
  };
  forecast: {
    date: string;
    temp_max_c: number | null;
    temp_min_c: number | null;
    precipitation_mm: number | null;
    condition: string;
  }[];
  last_updated: string;
}

interface RecommendationItem {
  id: number;
  category: string;
  severity: 'info' | 'warning' | 'action';
  title: string;
  message: string;
  trigger_explanation: string;
}

export const WeatherPage: React.FC = () => {
  const { t } = useI18n();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [locationQuery, setLocationQuery] = useState('');
  const [weather, setWeather] = useState<WeatherData | null>(null);
  const [weatherError, setWeatherError] = useState('');
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [loadingWeather, setLoadingWeather] = useState(true);
  const [loadingRecs, setLoadingRecs] = useState(true);

  const loadWeather = async (params?: Record<string, string | number>) => {
    setLoadingWeather(true);
    setWeatherError('');
    try {
      const res = await api.get<WeatherData>('/weather', { params });
      setWeather(res.data);
    } catch (err) {
      setWeather(null);
      setWeatherError(
        getErrorMessage(err, 'Weather service unavailable. Connect to internet and try again.')
      );
    } finally {
      setLoadingWeather(false);
    }
  };

  const loadRecommendations = async (farmId?: string) => {
    setLoadingRecs(true);
    try {
      const res = await api.get<RecommendationItem[]>('/recommendations', {
        params: { refresh: true, ...(farmId ? { farm_id: farmId } : {}) },
      });
      setRecs(res.data);
    } catch {
      // handled cleanly
    } finally {
      setLoadingRecs(false);
    }
  };

  useEffect(() => {
    api
      .get<Farm[]>('/farms')
      .then((r) => setFarms(r.data))
      .catch(() => {});
    void loadWeather();
    void loadRecommendations();
  }, []);

  const handleFarmChange = (id: string) => {
    setSelectedFarmId(id);
    if (id) {
      void loadWeather({ farm_id: id });
      void loadRecommendations(id);
    } else {
      void loadWeather(locationQuery ? { location: locationQuery } : undefined);
      void loadRecommendations();
    }
  };

  const useBrowserGps = () => {
    if (!navigator.geolocation) {
      setWeatherError('Geolocation is not supported by your browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        void loadWeather({ lat: pos.coords.latitude, lon: pos.coords.longitude });
      },
      () => setWeatherError('Location permission denied. Enter your district manually.')
    );
  };

  const dismissRec = async (id: number) => {
    await api.post(`/recommendations/${id}/dismiss`);
    setRecs((prev) => prev.filter((r) => r.id !== id));
  };

  const severityClasses = (sev: string) => {
    if (sev === 'warning') return 'border-amber-300 bg-amber-50';
    if (sev === 'action') return 'border-[#8B5228]/40 bg-orange-50';
    return 'border-[#D6D3C7] bg-[#EBF2EA]';
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1E3B23]">{t('weather.title')}</h1>
        <p className="text-sm text-gray-600 mt-1">{t('weather.subtitle')}</p>
      </div>

      {/* Selected Farm & Location Bar */}
      <div className="bg-white border border-[#E2E0D6] rounded-2xl p-4 grid grid-cols-1 md:grid-cols-4 gap-3">
        <select
          value={selectedFarmId}
          onChange={(e) => handleFarmChange(e.target.value)}
          className="rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-sm bg-white min-h-[44px]"
        >
          <option value="">{t('common.allFarms')} (Profile Location)</option>
          {farms.map((f) => (
            <option key={f.id} value={f.id}>
              {f.name} ({f.district})
            </option>
          ))}
        </select>

        <input
          type="text"
          placeholder="Or type location (e.g. Warangal, Telangana)"
          value={locationQuery}
          onChange={(e) => setLocationQuery(e.target.value)}
          className="md:col-span-2 rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-sm min-h-[44px]"
        />

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() =>
              void loadWeather(
                locationQuery
                  ? { location: locationQuery }
                  : selectedFarmId
                  ? { farm_id: selectedFarmId }
                  : undefined
              )
            }
            className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-[#2D5A34] text-white text-sm font-semibold min-h-[44px]"
          >
            <RefreshCw className="h-4 w-4" />
            <span>{t('weather.refreshWeather')}</span>
          </button>
          <button
            type="button"
            onClick={useBrowserGps}
            className="inline-flex items-center justify-center px-3 py-2.5 rounded-xl border border-[#2D5A34] text-[#2D5A34] text-sm font-semibold min-h-[44px]"
            title="Use browser GPS"
          >
            <MapPin className="h-4 w-4" />
          </button>
        </div>
      </div>

      {loadingWeather ? (
        <div className="text-sm text-gray-500">{t('common.loading')}</div>
      ) : weatherError ? (
        <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-sm text-[#8B5228]">
          {weatherError}
        </div>
      ) : (
        weather && (
          <div className="bg-white border border-[#E2E0D6] rounded-2xl p-6 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <h2 className="text-xl font-bold text-[#1E3B23] flex items-center gap-2">
                  <CloudSun className="h-6 w-6 text-[#2D5A34]" />
                  <span>{weather.location_name}</span>
                </h2>
                <p className="text-xs text-gray-500 mt-0.5">
                  {t('weather.lastUpdated')}: {new Date(weather.last_updated).toLocaleString()} •
                  Open-Meteo
                </p>
              </div>
              <span className="px-3 py-1 rounded-full bg-[#EBF2EA] text-[#1E3B23] text-sm font-semibold self-start">
                {weather.current.condition}
              </span>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="p-4 rounded-xl bg-[#FAF8F2] border border-[#E2E0D6]">
                <div className="flex items-center gap-1.5 text-xs text-gray-500">
                  <Thermometer className="h-4 w-4 text-[#8B5228]" />
                  <span>{t('weather.temperature')}</span>
                </div>
                <div className="text-2xl font-bold mt-1">{weather.current.temperature_c} °C</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FAF8F2] border border-[#E2E0D6]">
                <div className="flex items-center gap-1.5 text-xs text-gray-500">
                  <Droplets className="h-4 w-4 text-[#2D5A34]" />
                  <span>{t('weather.humidity')}</span>
                </div>
                <div className="text-2xl font-bold mt-1">{weather.current.humidity_pct}%</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FAF8F2] border border-[#E2E0D6]">
                <div className="flex items-center gap-1.5 text-xs text-gray-500">
                  <Wind className="h-4 w-4 text-[#1E3B23]" />
                  <span>{t('weather.windSpeed')}</span>
                </div>
                <div className="text-2xl font-bold mt-1">{weather.current.wind_speed_kmh} km/h</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FAF8F2] border border-[#E2E0D6]">
                <div className="flex items-center gap-1.5 text-xs text-gray-500">
                  <CloudRain className="h-4 w-4 text-[#2D5A34]" />
                  <span>{t('weather.rainForecast')}</span>
                </div>
                <div className="text-2xl font-bold mt-1">
                  {weather.current.rain_forecast_24h_mm ?? 0} mm
                </div>
              </div>
            </div>

            {weather.forecast.length > 0 && (
              <div className="h-52 pt-2">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={weather.forecast}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="temp_max_c"
                      name="Max °C"
                      stroke="#8B5228"
                      strokeWidth={2}
                    />
                    <Line
                      type="monotone"
                      dataKey="precipitation_mm"
                      name="Rain (mm)"
                      stroke="#2D5A34"
                      strokeWidth={2}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 pt-2">
              {weather.forecast.map((day) => (
                <div key={day.date} className="p-3 rounded-xl border border-[#E2E0D6] text-sm">
                  <div className="font-semibold text-[#1E3B23]">{day.date}</div>
                  <div className="text-xs text-gray-600 mt-1">{day.condition}</div>
                  <div className="mt-2 font-medium">
                    {day.temp_min_c}° – {day.temp_max_c}°C
                  </div>
                  <div className="text-xs text-gray-500">Rain: {day.precipitation_mm ?? 0} mm</div>
                </div>
              ))}
            </div>
          </div>
        )
      )}

      {/* Fieldwork Guidance */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold text-[#1E3B23]">Fieldwork Guidance</h2>
          <button
            type="button"
            onClick={() => void loadRecommendations(selectedFarmId || undefined)}
            className="text-sm font-semibold text-[#2D5A34] hover:underline"
          >
            {t('weather.generateAdvice')}
          </button>
        </div>

        {loadingRecs ? (
          <div className="text-sm text-gray-500">{t('common.loading')}</div>
        ) : recs.length === 0 ? (
          <div className="bg-white border border-[#E2E0D6] rounded-2xl p-6 text-sm text-gray-600">
            No active advisories for the selected farm.
          </div>
        ) : (
          <div className="space-y-3">
            {recs.map((rec) => (
              <div
                key={rec.id}
                className={`border rounded-2xl p-5 flex items-start justify-between gap-4 ${severityClasses(
                  rec.severity
                )}`}
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full bg-white text-xs font-semibold uppercase tracking-wide text-[#1E3B23] border border-[#E2E0D6]">
                      {rec.category}
                    </span>
                    <h3 className="font-bold text-[#262924]">{rec.title}</h3>
                  </div>
                  <p className="text-sm text-gray-700 leading-relaxed">{rec.message}</p>
                  <p className="text-xs text-gray-600 italic">{rec.trigger_explanation}</p>
                </div>
                <button
                  type="button"
                  onClick={() => void dismissRec(rec.id)}
                  className="p-1.5 rounded-lg hover:bg-white/80 text-gray-500"
                  aria-label="Dismiss guidance"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
