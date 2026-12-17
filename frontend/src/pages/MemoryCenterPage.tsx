import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Database,
  GitBranch,
  RefreshCw,
  Search,
  Sparkles,
  XCircle,
} from 'lucide-react';
import { api } from '../services/api';
import type { MemoryListResponse, RecalledMemoryItem } from '../types';
import { ErrorBanner, LoadingSpinner, SeverityBadge } from '../components/common/Badges';
import { useToast } from '../components/common/ToastProvider';

export function MemoryCenterPage() {
  const { pushToast } = useToast();
  const [data, setData] = useState<MemoryListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [recallQuery, setRecallQuery] = useState('database connection timeout resolution');
  const [recallResults, setRecallResults] = useState<RecalledMemoryItem[] | null>(null);
  const [recalling, setRecalling] = useState(false);

  const [reflectQuery, setReflectQuery] = useState(
    'What recurring patterns and confirmed fixes has OpsMind learned across database incidents?'
  );
  const [reflectionAnswer, setReflectionAnswer] = useState<string | null>(null);
  const [reflecting, setReflecting] = useState(false);

  const loadMemories = () => {
    setLoading(true);
    setError(null);
    api
      .getMemories()
      .then(setData)
      .catch((err) => setError((err as Error).message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadMemories();
  }, []);

  const handleRecall = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!recallQuery.trim()) return;
    setRecalling(true);
    try {
      const res = await api.recallMemory(recallQuery.trim(), 'mid');
      if (!res.connected) {
        pushToast({
          type: 'error',
          title: 'Hindsight Recall Unavailable',
          message: res.error || 'Hindsight is not connected.',
        });
      }
      setRecallResults(res.results);
    } catch (err) {
      pushToast({ type: 'error', title: 'Recall Failed', message: (err as Error).message });
    } finally {
      setRecalling(false);
    }
  };

  const handleReflect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reflectQuery.trim()) return;
    setReflecting(true);
    try {
      const res = await api.reflectMemory(reflectQuery.trim());
      if (!res.connected) {
        pushToast({
          type: 'error',
          title: 'Hindsight Reflect Unavailable',
          message: res.error || 'Hindsight is not connected.',
        });
      }
      setReflectionAnswer(res.answer || res.error || 'No reflection generated.');
    } catch (err) {
      pushToast({ type: 'error', title: 'Reflect Failed', message: (err as Error).message });
    } finally {
      setReflecting(false);
    }
  };

  const successfulFixes = (data?.local_relationships || []).filter((r) => r.solution_worked === true);
  const failedFixes = (data?.local_relationships || []).filter((r) => r.solution_worked === false);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Hindsight Memory Center
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Inspect persistent Hindsight memories, run live TEMPR recall queries, synthesize lessons with reflect,
            and review confirmed vs. failed resolutions.
          </p>
        </div>
        <button
          onClick={loadMemories}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Bank
        </button>
      </div>

      {loading && <LoadingSpinner label="Connecting to Hindsight Memory Bank..." />}
      {error && <ErrorBanner title="Memory Load Error" message={error} onRetry={loadMemories} />}

      {data && !loading && (
        <>
          {!data.connected && (
            <ErrorBanner
              title="Hindsight Persistent Memory Disconnected"
              message={
                data.error ||
                'Configure HINDSIGHT_API_URL and HINDSIGHT_API_KEY in .env to enable persistent retain/recall/reflect.'
              }
            />
          )}

          {/* Recall & Reflect Interactive Probes */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <form
              onSubmit={handleRecall}
              className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4"
            >
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                <Search className="w-4 h-4 text-brand-500" />
                Live Hindsight Recall (TEMPR Multi-Strategy Search)
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={recallQuery}
                  onChange={(e) => setRecallQuery(e.target.value)}
                  className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm"
                  placeholder="Query stored memories..."
                />
                <button
                  type="submit"
                  disabled={recalling}
                  className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-xs font-semibold"
                >
                  {recalling ? 'Recalling...' : 'Recall'}
                </button>
              </div>
              {recallResults && (
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {recallResults.length === 0 ? (
                    <p className="text-xs text-slate-500">No memories matched that query.</p>
                  ) : (
                    recallResults.map((r, i) => (
                      <div
                        key={r.memory_id || i}
                        className="rounded-xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1"
                      >
                        <span className="px-1.5 py-0.5 rounded bg-brand-500/15 text-brand-500 font-semibold uppercase text-[10px]">
                          {r.memory_type}
                        </span>
                        <p className="text-slate-800 dark:text-slate-200">{r.text}</p>
                      </div>
                    ))
                  )}
                </div>
              )}
            </form>

            <form
              onSubmit={handleReflect}
              className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4"
            >
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                <Sparkles className="w-4 h-4 text-purple-500" />
                Live Hindsight Reflect (Synthesized Reasoning)
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={reflectQuery}
                  onChange={(e) => setReflectQuery(e.target.value)}
                  className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm"
                  placeholder="Ask Hindsight to synthesize across incidents..."
                />
                <button
                  type="submit"
                  disabled={reflecting}
                  className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white text-xs font-semibold"
                >
                  {reflecting ? 'Reflecting...' : 'Reflect'}
                </button>
              </div>
              {reflectionAnswer && (
                <div className="rounded-xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 p-3.5 text-xs text-slate-800 dark:text-slate-200 whitespace-pre-wrap max-h-64 overflow-y-auto">
                  {reflectionAnswer}
                </div>
              )}
            </form>
          </div>

          {/* Stored Memories in Hindsight Bank */}
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Database className="w-4 h-4 text-brand-500" />
                <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                  Stored Memories in Hindsight Bank ({data.bank_id})
                </h2>
              </div>
              <span className="text-xs font-mono text-slate-500">{data.total} unit(s)</span>
            </div>

            {data.items.length === 0 ? (
              <p className="text-sm text-slate-500 dark:text-slate-400">
                No memory units returned from Hindsight bank yet. Analyze and confirm an incident to populate Hindsight.
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {data.items.map((item, idx) => (
                  <div
                    key={item.memory_id || idx}
                    className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-4 space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="px-2 py-0.5 rounded bg-brand-500/15 text-brand-500 font-semibold uppercase text-[10px]">
                        {item.memory_type}
                      </span>
                      {item.occurred_at && (
                        <span className="font-mono text-slate-400 text-[11px]">{item.occurred_at}</span>
                      )}
                    </div>
                    <p className="text-sm text-slate-800 dark:text-slate-200 leading-relaxed">{item.text}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Successful vs Failed Resolutions & Relationships */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-2xl border border-emerald-500/25 bg-white dark:bg-slate-900 p-5 space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-500">
                <CheckCircle2 className="w-4 h-4" />
                Confirmed Successful Resolutions ({successfulFixes.length})
              </div>
              {successfulFixes.length === 0 ? (
                <p className="text-xs text-slate-500">No confirmed successful resolutions yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {successfulFixes.map((r) => (
                    <div
                      key={r.incident_id}
                      className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-semibold">{r.incident_id}</span>
                        <SeverityBadge severity={r.severity} />
                      </div>
                      <p className="font-medium text-slate-800 dark:text-slate-200">{r.title}</p>
                      <p className="text-slate-600 dark:text-slate-400">{r.actual_resolution}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-rose-500/25 bg-white dark:bg-slate-900 p-5 space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-rose-500">
                <XCircle className="w-4 h-4" />
                Failed Resolutions Recorded ({failedFixes.length})
              </div>
              {failedFixes.length === 0 ? (
                <p className="text-xs text-slate-500">No failed resolutions recorded yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {failedFixes.map((r) => (
                    <div
                      key={r.incident_id}
                      className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-semibold">{r.incident_id}</span>
                        <SeverityBadge severity={r.severity} />
                      </div>
                      <p className="font-medium text-slate-800 dark:text-slate-200">{r.title}</p>
                      <p className="text-slate-600 dark:text-slate-400">{r.actual_resolution}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Historical Incident Relationships */}
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-3">
            <div className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
              <GitBranch className="w-4 h-4 text-brand-500" />
              Historical Incident & Service Relationships
            </div>
            {data.local_relationships.length === 0 ? (
              <p className="text-xs text-slate-500">No incident relationships logged yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="text-slate-500 border-b border-slate-200 dark:border-slate-800">
                    <tr>
                      <th className="py-2 pr-4">Incident ID</th>
                      <th className="py-2 pr-4">Service</th>
                      <th className="py-2 pr-4">Error Category</th>
                      <th className="py-2 pr-4">Hindsight Sync</th>
                      <th className="py-2">Document ID</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                    {data.local_relationships.map((rel) => (
                      <tr key={rel.incident_id}>
                        <td className="py-2.5 pr-4 font-mono font-semibold">{rel.incident_id}</td>
                        <td className="py-2.5 pr-4">{rel.service_name}</td>
                        <td className="py-2.5 pr-4">{rel.error_category}</td>
                        <td className="py-2.5 pr-4">
                          <span
                            className={
                              rel.hindsight_memory_stored ? 'text-emerald-500 font-semibold' : 'text-amber-500'
                            }
                          >
                            {rel.hindsight_memory_stored ? 'Synced' : 'Pending / Error'}
                          </span>
                        </td>
                        <td className="py-2.5 font-mono text-slate-400">
                          {rel.hindsight_document_id || '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
