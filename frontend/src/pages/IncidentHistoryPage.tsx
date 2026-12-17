import { useEffect, useState } from 'react';
import { ChevronDown, ChevronUp, History, Search } from 'lucide-react';
import { api } from '../services/api';
import type { Incident } from '../types';
import { ErrorBanner, LoadingSpinner, SeverityBadge, StatusBadge } from '../components/common/Badges';
import { AnalysisResultCard } from '../components/incident/AnalysisResultCard';

export function IncidentHistoryPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [status, setStatus] = useState('');
  const [worked, setWorked] = useState('');
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const fetchList = () => {
    setLoading(true);
    setError(null);
    api
      .listIncidents({ search, severity, status, worked })
      .then(setIncidents)
      .catch((err) => setError((err as Error).message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchList();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [severity, status, worked]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchList();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Incident History</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Search and filter past incidents, root causes, resolution status, and verified outcomes.
        </p>
      </div>

      {/* Filters */}
      <form
        onSubmit={handleSearchSubmit}
        className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 grid grid-cols-1 md:grid-cols-5 gap-3"
      >
        <div className="md:col-span-2 relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search ID, category, root cause, logs..."
            className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 pl-9 pr-3 py-2 text-xs"
          />
        </div>
        <select
          aria-label="Filter by severity"
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs"
        >
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
        <select
          aria-label="Filter by status"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs"
        >
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="investigating">Investigating</option>
          <option value="resolved">Resolved</option>
          <option value="failed">Failed</option>
        </select>
        <div className="flex gap-2">
          <select
            aria-label="Filter by outcome"
            value={worked}
            onChange={(e) => setWorked(e.target.value)}
            className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs"
          >
            <option value="">All Outcomes</option>
            <option value="true">Solution Worked</option>
            <option value="false">Solution Failed</option>
          </select>
          <button
            type="submit"
            className="px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold"
          >
            Go
          </button>
        </div>
      </form>

      {loading && <LoadingSpinner label="Loading incident history..." />}
      {error && <ErrorBanner title="Failed to load incident history" message={error} onRetry={fetchList} />}

      {!loading && !error && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
          {incidents.length === 0 ? (
            <div className="p-10 text-center space-y-2 text-slate-500 dark:text-slate-400">
              <History className="w-8 h-8 mx-auto opacity-50" />
              <p className="text-sm font-medium">No incidents matched your filters.</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950/60 border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400">
                  <tr>
                    <th className="py-3 px-4">Incident ID</th>
                    <th className="py-3 px-4">Timestamp</th>
                    <th className="py-3 px-4">Category</th>
                    <th className="py-3 px-4">Severity</th>
                    <th className="py-3 px-4">Root Cause</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Worked?</th>
                    <th className="py-3 px-4 text-right">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {incidents.map((inc) => {
                    const isOpen = expandedId === inc.id;
                    return (
                      <>
                        <tr
                          key={inc.id}
                          className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors"
                        >
                          <td className="py-3 px-4 font-mono font-semibold whitespace-nowrap">
                            {inc.id}
                            {inc.is_synthetic_demo && (
                              <span className="ml-1.5 px-1.5 py-0.5 rounded bg-purple-500/15 text-purple-500 text-[10px]">
                                DEMO
                              </span>
                            )}
                          </td>
                          <td className="py-3 px-4 font-mono text-slate-500 whitespace-nowrap">
                            {new Date(inc.created_at).toLocaleString()}
                          </td>
                          <td className="py-3 px-4 font-medium">{inc.error_category}</td>
                          <td className="py-3 px-4">
                            <SeverityBadge severity={inc.severity} />
                          </td>
                          <td className="py-3 px-4 max-w-xs truncate text-slate-700 dark:text-slate-300">
                            {inc.root_cause}
                          </td>
                          <td className="py-3 px-4">
                            <StatusBadge status={inc.resolution_status} worked={inc.solution_worked} />
                          </td>
                          <td className="py-3 px-4 font-semibold">
                            {inc.solution_worked === true && <span className="text-emerald-500">Yes</span>}
                            {inc.solution_worked === false && <span className="text-rose-500">No</span>}
                            {inc.solution_worked === null && <span className="text-slate-400">Pending</span>}
                          </td>
                          <td className="py-3 px-4 text-right">
                            <button
                              type="button"
                              onClick={() => setExpandedId(isOpen ? null : inc.id)}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 font-medium"
                            >
                              {isOpen ? (
                                <>
                                  Hide <ChevronUp className="w-3.5 h-3.5" />
                                </>
                              ) : (
                                <>
                                  Inspect <ChevronDown className="w-3.5 h-3.5" />
                                </>
                              )}
                            </button>
                          </td>
                        </tr>
                        {isOpen && (
                          <tr key={`${inc.id}-detail`}>
                            <td colSpan={8} className="p-4 bg-slate-50 dark:bg-slate-950/60">
                              <AnalysisResultCard
                                incident={inc}
                                onUpdated={(updated) =>
                                  setIncidents((prev) =>
                                    prev.map((item) => (item.id === updated.id ? updated : item))
                                  )
                                }
                              />
                            </td>
                          </tr>
                        )}
                      </>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
