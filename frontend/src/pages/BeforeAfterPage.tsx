import React, { useEffect, useState } from 'react';
import { GitCompare, Play } from 'lucide-react';
import { api } from '../services/api';
import type { DemoScenario, MemoryComparisonResponse } from '../../src/types';
import { ErrorBanner, LoadingSpinner } from '../components/common/Badges';
import { BeforeAfterPanel } from '../components/incident/BeforeAfterPanel';
import { useToast } from '../components/common/ToastProvider';

export function BeforeAfterPage() {
  const { pushToast } = useToast();
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [logs, setLogs] = useState('');
  const [serviceName, setServiceName] = useState('checkout-service');
  const [deploymentVersion, setDeploymentVersion] = useState('v2.15.2');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [comparison, setComparison] = useState<MemoryComparisonResponse | null>(null);

  useEffect(() => {
    api
      .getDemoScenarios()
      .then((list) => {
        setScenarios(list);
        const step2 = list.find((s) => s.key === 'db_timeout_recurring') || list[0];
        if (step2) {
          setLogs(step2.logs);
          setServiceName(step2.service_name);
          setDeploymentVersion(step2.deployment_version);
        }
      })
      .catch(() => {});
  }, []);

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    if (logs.trim().length < 10) {
      pushToast({
        type: 'error',
        title: 'Logs required',
        message: 'Provide at least 10 characters of logs to compare.',
      });
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.compareMemory({
        logs,
        service_name: serviceName.trim() || 'unknown-service',
        deployment_version: deploymentVersion.trim() || 'unknown',
      });
      setComparison(res);
      pushToast({
        type: 'success',
        title: 'Comparison Ready',
        message: `Compared stateless analysis vs. ${res.retrieved_memory_count} recalled Hindsight memory item(s).`,
      });
    } catch (err) {
      const msg = (err as Error).message;
      setError(msg);
      pushToast({ type: 'error', title: 'Comparison Failed', message: msg });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-500/10 text-brand-500 text-xs font-semibold mb-2">
          <GitCompare className="w-3.5 h-3.5" />
          Judges&apos; Showcase Feature
        </div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Before Memory vs. After Memory
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Run the exact same incident logs through a stateless LLM (without Hindsight) and through the
          Hindsight-augmented agent to observe how historical incidents change root-cause prioritization.
        </p>
      </div>

      <form
        onSubmit={handleCompare}
        className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-sm"
      >
        {scenarios.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400">Load Synthetic Sample:</span>
            {scenarios.map((s) => (
              <button
                key={s.key}
                type="button"
                onClick={() => {
                  setLogs(s.logs);
                  setServiceName(s.service_name);
                  setDeploymentVersion(s.deployment_version);
                }}
                className="px-3 py-1 rounded-lg text-xs font-medium border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                Step {s.step_number}: {s.service_name}
              </button>
            ))}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Service Name
            </label>
            <input
              type="text"
              value={serviceName}
              onChange={(e) => setServiceName(e.target.value)}
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm"
            />
          </div>
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Deployment Version
            </label>
            <input
              type="text"
              value={deploymentVersion}
              onChange={(e) => setDeploymentVersion(e.target.value)}
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm"
            />
          </div>
        </div>

        <textarea
          rows={6}
          value={logs}
          onChange={(e) => setLogs(e.target.value)}
          className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-950 text-slate-100 px-4 py-3 text-xs font-mono leading-relaxed"
          placeholder="Paste error logs to compare Before Memory vs After Memory..."
        />

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold"
          >
            <Play className="w-4 h-4" />
            {loading ? 'Running Side-by-Side Comparison...' : 'Run Before vs After Comparison'}
          </button>
        </div>
      </form>

      {loading && <LoadingSpinner label="Comparing stateless vs. Hindsight-augmented diagnosis..." />}
      {error && <ErrorBanner title="Comparison Error" message={error} />}
      {comparison && !loading && <BeforeAfterPanel comparison={comparison} />}
    </div>
  );
}
