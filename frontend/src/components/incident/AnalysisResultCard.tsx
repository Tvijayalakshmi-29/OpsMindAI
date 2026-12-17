import React, { useState } from 'react';
import {
  Brain,
  CheckCircle2,
  Cpu,
  Database,
  Lightbulb,
  ShieldAlert,
  ShieldCheck,
  Terminal,
  Wrench,
  XCircle,
} from 'lucide-react';
import type { Incident } from '../../types';
import { ConfidenceMeter, SeverityBadge, StatusBadge } from '../common/Badges';
import { api } from '../../services/api';
import { useToast } from '../common/ToastProvider';

interface Props {
  incident: Incident;
  suggestedResolutionHint?: string;
  onUpdated?: (updated: Incident) => void;
}

export function AnalysisResultCard({ incident, suggestedResolutionHint, onUpdated }: Props) {
  const { pushToast } = useToast();
  const [worked, setWorked] = useState<boolean>(incident.solution_worked ?? true);
  const [actualResolution, setActualResolution] = useState<string>(
    incident.actual_resolution || suggestedResolutionHint || ''
  );
  const [engineerFeedback, setEngineerFeedback] = useState<string>(incident.engineer_feedback || '');
  const [resMinutes, setResMinutes] = useState<string>(
    incident.resolution_time_minutes ? String(incident.resolution_time_minutes) : '12'
  );
  const [submitting, setSubmitting] = useState(false);

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (actualResolution.trim().length < 5) {
      pushToast({
        type: 'error',
        title: 'Resolution required',
        message: 'Describe the resolution attempted (minimum 5 characters).',
      });
      return;
    }
    setSubmitting(true);
    try {
      const updated = await api.submitFeedback(incident.id, {
        solution_worked: worked,
        actual_resolution: actualResolution.trim(),
        engineer_feedback: engineerFeedback.trim(),
        resolution_time_minutes: resMinutes ? Number(resMinutes) : undefined,
      });
      onUpdated?.(updated);
      pushToast({
        type: updated.hindsight_memory_stored ? 'success' : 'info',
        title: updated.hindsight_memory_stored
          ? 'Feedback & Memory Stored in Hindsight'
          : 'Feedback Saved Locally (Hindsight Unavailable)',
        message: updated.hindsight_memory_stored
          ? `Incident ${updated.id} outcome retained in Hindsight for future learning.`
          : updated.hindsight_error || 'Check Hindsight credentials to persist long-term memory.',
      });
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Failed to submit feedback',
        message: (err as Error).message,
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs px-2.5 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-semibold">
                {incident.id}
              </span>
              <SeverityBadge severity={incident.severity} />
              <StatusBadge status={incident.resolution_status} worked={incident.solution_worked} />
              {incident.is_synthetic_demo && (
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-purple-500/15 text-purple-500 border border-purple-500/30">
                  SYNTHETIC DEMO DATA
                </span>
              )}
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white pt-1">{incident.title}</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 font-mono">
              Service: {incident.service_name} • Deploy: {incident.deployment_version} • Category:{' '}
              {incident.error_category} • Model: {incident.model_used}
            </p>
          </div>

          <div className="flex flex-col items-end gap-1.5 text-xs">
            <span
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full font-medium border ${
                incident.hindsight_memory_stored
                  ? 'bg-emerald-500/10 text-emerald-500 border-emerald-500/30'
                  : 'bg-amber-500/10 text-amber-500 border-amber-500/30'
              }`}
            >
              <Database className="w-3.5 h-3.5" />
              {incident.hindsight_memory_stored ? 'Retained in Hindsight' : 'Not Synced to Hindsight'}
            </span>
            {incident.redactions_applied > 0 && (
              <span className="text-[11px] text-slate-500 dark:text-slate-400">
                Sanitizer redacted {incident.redactions_applied} secret(s)
              </span>
            )}
          </div>
        </div>

        {incident.hindsight_error && (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-700 dark:text-amber-300 flex items-start gap-2">
            <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
            <span>
              <strong>Hindsight Notice:</strong> {incident.hindsight_error}
            </span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 pt-2">
          <div className="lg:col-span-2 space-y-4">
            <div className="rounded-xl bg-slate-50 dark:bg-slate-950/60 p-4 border border-slate-200/70 dark:border-slate-800">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                <Cpu className="w-3.5 h-3.5 text-brand-500" />
                AI Diagnosis
              </div>
              <p className="text-sm text-slate-800 dark:text-slate-200 leading-relaxed">
                {incident.ai_diagnosis}
              </p>
            </div>

            <div className="rounded-xl bg-slate-50 dark:bg-slate-950/60 p-4 border border-slate-200/70 dark:border-slate-800">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                <Wrench className="w-3.5 h-3.5 text-orange-500" />
                Identified Root Cause
              </div>
              <p className="text-sm font-medium text-slate-900 dark:text-slate-100 leading-relaxed">
                {incident.root_cause}
              </p>
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 dark:bg-slate-950/60 p-4 border border-slate-200/70 dark:border-slate-800 flex flex-col justify-between">
            <ConfidenceMeter score={incident.confidence_score} explanation={incident.confidence_explanation} />
            <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
              Similar Hindsight Memories Recalled:{' '}
              <strong className="text-slate-900 dark:text-white">{incident.similar_incidents.length}</strong>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-emerald-500/25 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-emerald-600 dark:text-emerald-400">
            <Brain className="w-4 h-4" />
            Retrieved Historical Facts (Hindsight)
          </div>
          {incident.historical_facts.length > 0 ? (
            <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
              {incident.historical_facts.map((fact, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-emerald-500 mt-1">•</span>
                  <span>{fact}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500 dark:text-slate-400 italic">
              No verified historical facts matched this incident yet (cold-start or disconnected memory).
            </p>
          )}
        </div>

        <div className="rounded-2xl border border-brand-500/25 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-brand-600 dark:text-brand-400">
            <Lightbulb className="w-4 h-4" />
            New AI Hypotheses (Current Logs)
          </div>
          {incident.new_hypotheses.length > 0 ? (
            <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
              {incident.new_hypotheses.map((hyp, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-brand-500 mt-1">•</span>
                  <span>{hyp}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500 dark:text-slate-400 italic">No additional hypotheses recorded.</p>
          )}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <h4 className="text-base font-semibold text-slate-900 dark:text-white">
            Recommended Troubleshooting Steps
          </h4>
          <span className="inline-flex items-center gap-1.5 text-xs text-amber-600 dark:text-amber-400 font-medium">
            <ShieldCheck className="w-4 h-4" />
            Advisory only — human approval required
          </span>
        </div>
        <div className="space-y-3">
          {incident.recommended_steps.map((item, idx) => (
            <div
              key={idx}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-4 space-y-2"
            >
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {idx + 1}. {item.step}
                </p>
                {item.requires_human_approval && (
                  <span className="shrink-0 px-2 py-0.5 rounded text-[11px] font-medium bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                    Human Review
                  </span>
                )}
              </div>
              {item.rationale && (
                <p className="text-xs text-slate-600 dark:text-slate-400">{item.rationale}</p>
              )}
              {item.command_hint && (
                <div className="flex items-center gap-2 rounded-lg bg-slate-900 text-slate-100 px-3 py-2 text-xs font-mono overflow-x-auto">
                  <Terminal className="w-3.5 h-3.5 text-brand-400 shrink-0" />
                  <code>{item.command_hint}</code>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-3">
        <h4 className="text-base font-semibold text-slate-900 dark:text-white flex items-center gap-2">
          <Brain className="w-4 h-4 text-brand-500" />
          Similar Incidents Recalled from Hindsight ({incident.similar_incidents.length})
        </h4>
        {incident.similar_incidents.length === 0 ? (
          <p className="text-sm text-slate-500 dark:text-slate-400">
            No matching historical memories were returned from Hindsight for this incident.
          </p>
        ) : (
          <div className="space-y-2.5">
            {incident.similar_incidents.map((mem, idx) => (
              <div
                key={mem.memory_id || idx}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-3.5 text-xs space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="px-2 py-0.5 rounded bg-brand-500/15 text-brand-600 dark:text-brand-400 font-semibold uppercase text-[10px]">
                    {mem.memory_type}
                  </span>
                  {mem.occurred_at && (
                    <span className="font-mono text-slate-400">{mem.occurred_at}</span>
                  )}
                </div>
                <p className="text-sm text-slate-800 dark:text-slate-200 leading-relaxed">{mem.text}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      <form
        onSubmit={handleFeedbackSubmit}
        className="rounded-2xl border border-brand-500/30 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-sm"
      >
        <div>
          <h4 className="text-base font-semibold text-slate-900 dark:text-white">
            Close the Learning Loop — Did the Recommended Solution Work?
          </h4>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Confirm the actual fix and outcome. OpsMind stores this in Hindsight so future incidents learn from your
            verification.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => setWorked(true)}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium border transition-colors ${
              worked
                ? 'bg-emerald-500/15 border-emerald-500 text-emerald-600 dark:text-emerald-400'
                : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400'
            }`}
          >
            <CheckCircle2 className="w-4 h-4" />
            Yes, Solution Worked
          </button>
          <button
            type="button"
            onClick={() => setWorked(false)}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium border transition-colors ${
              !worked
                ? 'bg-rose-500/15 border-rose-500 text-rose-600 dark:text-rose-400'
                : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400'
            }`}
          >
            <XCircle className="w-4 h-4" />
            No, Solution Failed
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="md:col-span-3 space-y-1.5">
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Actual Resolution Applied *
            </label>
            <textarea
              rows={2}
              value={actualResolution}
              onChange={(e) => setActualResolution(e.target.value)}
              placeholder="e.g., Increased HikariCP maximumPoolSize from 10 to 30 and patched unclosed DB session..."
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Resolution Time (min)
            </label>
            <input
              type="number"
              min="0"
              step="0.5"
              value={resMinutes}
              onChange={(e) => setResMinutes(e.target.value)}
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
            Engineer Notes / Lessons Learned
          </label>
          <input
            type="text"
            value={engineerFeedback}
            onChange={(e) => setEngineerFeedback(e.target.value)}
            placeholder="Optional context for future on-call engineers..."
            className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold transition-colors"
          >
            {submitting ? 'Saving to Hindsight...' : 'Confirm Outcome & Retain in Hindsight'}
          </button>
        </div>
      </form>
    </div>
  );
}
