import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  Brain,
  CheckCircle2,
  Clock,
  RefreshCw,
  Repeat,
  Sparkles,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type { AnalyticsOverview } from '../types';
import { ErrorBanner, LoadingSpinner, SeverityBadge, StatusBadge } from '../components/common/Badges';

function KpiCard({
  label,
  value,
  sub,
  icon: Icon,
  accent,
}: {
  label: string;
  value: string | number;
  sub: string;
  icon: React.ComponentType<{ className?: string }>;
  accent: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
          <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1.5">{value}</p>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1">{sub}</p>
        </div>
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${accent}`}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </div>
  );
}

export function DashboardPage() {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    api
      .getAnalytics()
      .then(setData)
      .catch((err) => setError((err as Error).message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingSpinner label="Loading OpsMind telemetry..." />;
  if (error) return <ErrorBanner title="Failed to load dashboard" message={error} onRetry={load} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Incident Command Dashboard
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Real-time production incident triage powered by Groq + Hindsight persistent memory.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={load}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <Link
            to="/analyzer"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold"
          >
            Analyze Incident
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <KpiCard
          label="Total Incidents"
          value={data.total_incidents}
          sub={`${data.hindsight_synced_count} synced to Hindsight`}
          icon={Activity}
          accent="bg-brand-500/15 text-brand-500"
        />
        <KpiCard
          label="Active Incidents"
          value={data.active_incidents}
          sub="Open or investigating"
          icon={AlertOctagon}
          accent="bg-amber-500/15 text-amber-500"
        />
        <KpiCard
          label="Resolved Incidents"
          value={data.resolved_incidents}
          sub={
            data.successful_resolution_rate !== null
              ? `${data.successful_resolution_rate}% fix success`
              : 'Awaiting feedback'
          }
          icon={CheckCircle2}
          accent="bg-emerald-500/15 text-emerald-500"
        />
        <KpiCard
          label="Recurring Incidents"
          value={data.recurring_incidents}
          sub="Matched existing categories"
          icon={Repeat}
          accent="bg-purple-500/15 text-purple-500"
        />
        <KpiCard
          label="Avg Resolution Time"
          value={
            data.avg_resolution_time_minutes !== null
              ? `${data.avg_resolution_time_minutes}m`
              : '—'
          }
          sub="From confirmed feedback"
          icon={Clock}
          accent="bg-sky-500/15 text-sky-500"
        />
        <KpiCard
          label="AI Recommendations"
          value={data.ai_recommendations_count}
          sub="Actionable steps generated"
          icon={Sparkles}
          accent="bg-indigo-500/15 text-indigo-500"
        />
      </div>

      {/* Trends + Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                Incident Trends
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Daily incident volume vs. confirmed resolutions
              </p>
            </div>
          </div>
          {data.incident_trends.length === 0 ? (
            <div className="py-16 text-center text-sm text-slate-500 dark:text-slate-400">
              No incidents recorded yet. Launch a Demo Scenario or analyze logs in the Incident Analyzer.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.incident_trends}>
                  <defs>
                    <linearGradient id="totalGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="resolvedGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#64748b" />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} stroke="#64748b" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      borderColor: '#1e293b',
                      borderRadius: '12px',
                      color: '#f8fafc',
                      fontSize: '12px',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="total"
                    name="Total"
                    stroke="#6366f1"
                    fill="url(#totalGrad)"
                    strokeWidth={2}
                  />
                  <Area
                    type="monotone"
                    dataKey="resolved"
                    name="Resolved"
                    stroke="#10b981"
                    fill="url(#resolvedGrad)"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 flex flex-col justify-between space-y-4">
          <div className="space-y-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/15 text-emerald-500 flex items-center justify-center">
              <Brain className="w-5 h-5" />
            </div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Self-Learning Demo Workflow
            </h2>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Demonstrate how OpsMind evolves from cold-start diagnosis to context-aware memory recall using
              the 3-step synthetic database incident sequence and Before vs. After Memory comparison.
            </p>
          </div>
          <div className="space-y-2.5">
            <Link
              to="/analyzer"
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold"
            >
              Open Guided Demo in Analyzer
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
            <Link
              to="/compare"
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold"
            >
              Compare Before vs After Memory
            </Link>
          </div>
        </div>
      </div>

      {/* Recent Incident Activity */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Recent Incident Activity
          </h2>
          <Link to="/history" className="text-xs font-semibold text-brand-500 hover:underline">
            View all incidents →
          </Link>
        </div>

        {data.recent_activity.length === 0 ? (
          <p className="text-sm text-slate-500 dark:text-slate-400 py-4">
            No incident history yet. Run your first incident analysis to populate activity.
          </p>
        ) : (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {data.recent_activity.map((inc) => (
              <div key={inc.id} className="py-3.5 flex flex-wrap items-center justify-between gap-3">
                <div className="space-y-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-slate-500">{inc.id}</span>
                    <SeverityBadge severity={inc.severity} />
                    <StatusBadge status={inc.resolution_status} worked={inc.solution_worked} />
                    {inc.is_synthetic_demo && (
                      <span className="text-[10px] px-2 py-0.5 rounded bg-purple-500/15 text-purple-500 font-semibold">
                        DEMO
                      </span>
                    )}
                  </div>
                  <p className="text-sm font-medium text-slate-900 dark:text-slate-100 truncate">
                    {inc.title}
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                    {inc.service_name} • {inc.error_category} • Recalled {inc.similar_incidents.length} memories
                  </p>
                </div>
                <span className="text-xs font-mono text-slate-400">
                  {new Date(inc.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
