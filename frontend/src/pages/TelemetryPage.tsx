import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { getTelemetry } from "../api/client";
import type { TelemetryData } from "../types";

interface MetricCardProps {
  label: string;
  value: string | number;
  subtitle?: string;
  color?: string;
}

function MetricCard({ label, value, subtitle, color = "text-gray-900" }: MetricCardProps) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
      <p className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">{label}</p>
      <p className={`text-3xl font-bold ${color}`}>{value}</p>
      {subtitle && <p className="text-xs text-gray-400 mt-1">{subtitle}</p>}
    </div>
  );
}

export function TelemetryPage() {
  const [data, setData] = useState<TelemetryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await getTelemetry();
      setData(d);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load telemetry");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const interval = setInterval(load, 15_000);
    return () => clearInterval(interval);
  }, []);

  const formatMinute = (minute: string) => minute.slice(11, 16); // "HH:MM"

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-screen-xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Link to="/" className="flex items-center gap-2 text-gray-500 hover:text-gray-900">
              <span>←</span>
              <span className="text-sm">Back to Search</span>
            </Link>
          </div>
          <h1 className="text-lg font-bold text-gray-900">Telemetry Dashboard</h1>
          <button
            onClick={load}
            disabled={loading}
            className="text-sm text-blue-600 hover:text-blue-800 disabled:opacity-50"
          >
            {loading ? "Loading..." : "Refresh"}
          </button>
        </div>
      </header>

      <div className="max-w-screen-xl mx-auto px-4 py-6 space-y-6">
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-4">
            <p className="text-red-800 font-medium">Error loading telemetry</p>
            <p className="text-red-600 text-sm mt-1">{error}</p>
          </div>
        )}

        {loading && !data && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="bg-white border border-gray-200 rounded-xl p-5 animate-pulse">
                <div className="h-3 bg-gray-200 rounded w-1/2 mb-3" />
                <div className="h-8 bg-gray-200 rounded w-2/3" />
              </div>
            ))}
          </div>
        )}

        {data && (
          <>
            {/* Metric Cards */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <MetricCard
                label="Total Searches"
                value={data.total_searches.toLocaleString()}
                color="text-blue-700"
              />
              <MetricCard
                label="P50 Latency"
                value={`${data.p50_ms.toFixed(0)}ms`}
                subtitle="Median response time"
                color="text-green-700"
              />
              <MetricCard
                label="P95 Latency"
                value={`${data.p95_ms.toFixed(0)}ms`}
                subtitle="95th percentile"
                color="text-amber-700"
              />
              <MetricCard
                label="Zero-Result Rate"
                value={`${(data.zero_result_rate * 100).toFixed(1)}%`}
                subtitle="Queries with no results"
                color={data.zero_result_rate > 0.1 ? "text-red-700" : "text-gray-900"}
              />
            </div>

            {/* Query Volume Chart */}
            <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-gray-700 mb-4">
                Query Volume (last 60 min)
              </h2>
              {data.query_volume_per_minute.length === 0 ? (
                <p className="text-sm text-gray-400 text-center py-8">
                  No data yet — run some searches first.
                </p>
              ) : (
                <ResponsiveContainer width="100%" height={220}>
                  <LineChart data={data.query_volume_per_minute}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis
                      dataKey="minute"
                      tickFormatter={formatMinute}
                      tick={{ fontSize: 11 }}
                    />
                    <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                    <Tooltip
                      labelFormatter={(v) => `Time: ${v}`}
                      formatter={(v: number) => [v, "Queries"]}
                    />
                    <Line
                      type="monotone"
                      dataKey="count"
                      stroke="#3b82f6"
                      strokeWidth={2}
                      dot={false}
                      name="Queries"
                    />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>

            {/* Latency Over Time Chart */}
            <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-gray-700 mb-4">
                Latency Over Time (p50 / p95)
              </h2>
              {data.latency_over_time.length === 0 ? (
                <p className="text-sm text-gray-400 text-center py-8">
                  No data yet — run some searches first.
                </p>
              ) : (
                <ResponsiveContainer width="100%" height={220}>
                  <LineChart data={data.latency_over_time}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis
                      dataKey="minute"
                      tickFormatter={formatMinute}
                      tick={{ fontSize: 11 }}
                    />
                    <YAxis unit="ms" tick={{ fontSize: 11 }} />
                    <Tooltip
                      labelFormatter={(v) => `Time: ${v}`}
                      formatter={(v: number, name: string) => [`${v.toFixed(0)}ms`, name]}
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="p50_ms"
                      stroke="#22c55e"
                      strokeWidth={2}
                      dot={false}
                      name="p50"
                    />
                    <Line
                      type="monotone"
                      dataKey="p95_ms"
                      stroke="#f59e0b"
                      strokeWidth={2}
                      dot={false}
                      name="p95"
                    />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>

            {/* Top Queries Chart */}
            <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-gray-700 mb-4">Top 10 Queries</h2>
              {data.top_queries.length === 0 ? (
                <p className="text-sm text-gray-400 text-center py-8">
                  No data yet — run some searches first.
                </p>
              ) : (
                <ResponsiveContainer width="100%" height={Math.max(200, data.top_queries.length * 36)}>
                  <BarChart
                    data={[...data.top_queries].reverse()}
                    layout="vertical"
                    margin={{ left: 16, right: 16 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis type="number" tick={{ fontSize: 11 }} allowDecimals={false} />
                    <YAxis
                      type="category"
                      dataKey="query"
                      width={160}
                      tick={{ fontSize: 11 }}
                    />
                    <Tooltip formatter={(v: number) => [v, "searches"]} />
                    <Bar dataKey="count" name="Searches" radius={[0, 4, 4, 0]}>
                      {data.top_queries.map((_, index) => (
                        <Cell
                          key={index}
                          fill={`hsl(${220 - index * 15}, 70%, ${55 + index * 3}%)`}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>

            <p className="text-xs text-gray-400 text-center">
              Auto-refreshes every 15 seconds · In-memory telemetry (resets on restart)
            </p>
          </>
        )}
      </div>
    </div>
  );
}
