import React, { useEffect, useRef, useState } from 'react';
import { FileUp, Play, RotateCcw, SearchCode, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import type { DemoScenario, Incident } from '../types';
import { ErrorBanner, LoadingSpinner } from '../components/common/Badges';
import { useToast } from '../components/common/ToastProvider';
import { AnalysisResultCard } from '../components/incident/AnalysisResultCard';

export function IncidentAnalyzerPage() {
  const { pushToast } = useToast();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [logs, setLogs] = useState('');
  const [serviceName, setServiceName] = useState('checkout-service');
  const [deploymentVersion, setDeploymentVersion] = useState('v2.14.0');
  const [title, setTitle] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Incident | null>(null);
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [activeScenarioHint, setActiveScenarioHint] = useState<string | undefined>(undefined);
  const [isDemoLog, setIsDemoLog] = useState(false);

  useEffect(() => {
    api
      .getDemoScenarios()
      .then(setScenarios)
      .catch(() => {
        // Non-fatal if demo list fails to load initially
      });
  }, []);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (logs.trim().length < 10) {
      pushToast({
        type: 'error',
        title: 'Logs too short',
        message: 'Paste at least 10 characters of error logs before analyzing.',
      });
      return;
    }
    setAnalyzing(true);
    setError(null);
    try {
      const incident = await api.analyzeIncident({
        logs,
        service_name: serviceName.trim() || 'unknown-service',
        deployment_version: deploymentVersion.trim() || 'unknown',
        title: title.trim() || undefined,
        is_synthetic_demo: isDemoLog,
      });
      setResult(incident);
      pushToast({
        type: 'success',
        title: 'Incident Analysis Complete',
        message: `Analyzed with ${incident.model_used}; recalled ${incident.similar_incidents.length} Hindsight memories.`,
      });
    } catch (err) {
      const msg = (err as Error).message;
      setError(msg);
      pushToast({ type: 'error', title: 'Analysis Failed', message: msg });
    } finally {
      setAnalyzing(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setAnalyzing(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('service_name', serviceName.trim() || 'unknown-service');
      formData.append('deployment_version', deploymentVersion.trim() || 'unknown');
      if (title.trim()) formData.append('title', title.trim());

      const incident = await api.uploadIncidentLog(formData);
      setLogs(incident.raw_logs_sanitized);
      setResult(incident);
      setIsDemoLog(false);
      pushToast({
        type: 'success',
        title: 'Log File Uploaded & Analyzed',
        message: `${file.name} processed safely (${incident.redactions_applied} redactions).`,
      });
    } catch (err) {
      const msg = (err as Error).message;
      setError(msg);
      pushToast({ type: 'error', title: 'Upload Failed', message: msg });
    } finally {
      setAnalyzing(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleLoadAndRunScenario = async (scenario: DemoScenario, runImmediately: boolean) => {
    setLogs(scenario.logs);
    setServiceName(scenario.service_name);
    setDeploymentVersion(scenario.deployment_version);
    setTitle(scenario.title);
    setActiveScenarioHint(scenario.suggested_confirmed_resolution);
    setIsDemoLog(true);

    if (!runImmediately) {
      pushToast({
        type: 'info',
        title: `Loaded Demo Step #${scenario.step_number}`,
        message: scenario.expected_learning_behavior,
      });
      return;
    }

    setAnalyzing(true);
    setError(null);
    try {
      const incident = await api.runDemoScenario(scenario.key);
      setResult(incident);
      pushToast({
        type: 'success',
        title: `Demo Step #${scenario.step_number} Analyzed`,
        message: `Recalled ${incident.similar_incidents.length} historical memory item(s) from Hindsight.`,
      });
    } catch (err) {
      const msg = (err as Error).message;
      setError(msg);
      pushToast({ type: 'error', title: 'Demo Run Failed', message: msg });
    } finally {
      setAnalyzing(false);
    }
  };

  const handleResetDemo = async () => {
    try {
      const res = await api.resetDemoData();
      setResult(null);
      pushToast({ type: 'info', title: 'Demo Records Cleared', message: res.message });
    } catch (err) {
      pushToast({ type: 'error', title: 'Reset Failed', message: (err as Error).message });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Incident Analyzer</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Paste production logs or upload a log file. OpsMind sanitizes secrets, recalls Hindsight history, and
            diagnoses root causes via Groq tool calling.
          </p>
        </div>
      </div>

      {/* Guided Demo Mode Strip */}
      {scenarios.length > 0 && (
        <div className="rounded-2xl border border-purple-500/30 bg-purple-500/[0.04] p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-purple-500" />
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
                Guided Demo Mode (Synthetic Incident Data)
              </h2>
            </div>
            <button
              type="button"
              onClick={handleResetDemo}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset Local Demo History
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {scenarios.map((sc) => (
              <div
                key={sc.key}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3.5 flex flex-col justify-between gap-3"
              >
                <div className="space-y-1">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-purple-500">
                    Demo Step {sc.step_number}
                  </span>
                  <h3 className="text-xs font-semibold text-slate-900 dark:text-white">{sc.title}</h3>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">
                    {sc.expected_learning_behavior}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={analyzing}
                    onClick={() => handleLoadAndRunScenario(sc, true)}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white text-xs font-semibold"
                  >
                    <Play className="w-3 h-3" />
                    Run Step {sc.step_number}
                  </button>
                  <button
                    type="button"
                    disabled={analyzing}
                    onClick={() => handleLoadAndRunScenario(sc, false)}
                    className="px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                  >
                    Load
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Input Form */}
      <form
        onSubmit={handleAnalyze}
        className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-sm"
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Service Name
            </label>
            <input
              type="text"
              value={serviceName}
              onChange={(e) => setServiceName(e.target.value)}
              placeholder="e.g., checkout-service"
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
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
              placeholder="e.g., v2.14.0"
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Incident Title (Optional)
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Auto-generated if left blank"
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="incident-logs" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Application / Server Error Logs *
            </label>
            <span className="text-[11px] text-slate-400">
              Secrets, tokens & DB passwords are automatically redacted before AI/memory ingestion
            </span>
          </div>
          <textarea
            id="incident-logs"
            rows={8}
            value={logs}
            onChange={(e) => {
              setLogs(e.target.value);
              setIsDemoLog(false);
            }}
            placeholder="Paste stack traces, HikariCP/PostgreSQL errors, Kubernetes pod logs, or HTTP 5xx traces..."
            className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-950 text-slate-100 px-4 py-3 text-xs font-mono leading-relaxed focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <input
              ref={fileInputRef}
              type="file"
              accept=".log,.txt,.json"
              onChange={handleFileUpload}
              className="hidden"
              id="log-file-upload"
            />
            <button
              type="button"
              disabled={analyzing}
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-50"
            >
              <FileUp className="w-4 h-4" />
              Upload Log File (.log, .txt, .json)
            </button>
          </div>

          <button
            type="submit"
            disabled={analyzing}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold shadow-sm"
          >
            <SearchCode className="w-4 h-4" />
            {analyzing ? 'Analyzing Incident & Recalling Memory...' : 'Analyze Incident'}
          </button>
        </div>
      </form>

      {analyzing && <LoadingSpinner label="Querying Hindsight memory & executing Groq diagnosis pipeline..." />}
      {error && <ErrorBanner title="Incident Analysis Error" message={error} />}
      {result && !analyzing && (
        <AnalysisResultCard
          incident={result}
          suggestedResolutionHint={activeScenarioHint}
          onUpdated={setResult}
        />
      )}
    </div>
  );
}
