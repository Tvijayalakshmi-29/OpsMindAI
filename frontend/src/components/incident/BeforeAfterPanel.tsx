import { Brain, CheckCircle2, GitCompare, ShieldAlert, Sparkles, XCircle } from 'lucide-react';
import type { MemoryComparisonResponse, MemoryComparisonSide } from '../../types';
import { ConfidenceMeter, SeverityBadge } from '../common/Badges';

function SideCard({
  title,
  subtitle,
  side,
  accent,
}: {
  title: string;
  subtitle: string;
  side: MemoryComparisonSide;
  accent: 'neutral' | 'hindsight';
}) {
  const borderClass =
    accent === 'hindsight'
      ? 'border-emerald-500/40 bg-emerald-500/[0.03]'
      : 'border-slate-200 dark:border-slate-800';

  return (
    <div className={`rounded-2xl border ${borderClass} bg-white dark:bg-slate-900 p-6 space-y-4`}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <span
            className={`inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider ${
              accent === 'hindsight' ? 'text-emerald-500' : 'text-slate-500 dark:text-slate-400'
            }`}
          >
            {accent === 'hindsight' ? <Brain className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
            {title}
          </span>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{subtitle}</p>
        </div>
        <SeverityBadge severity={side.severity} />
      </div>

      <ConfidenceMeter score={side.confidence_score} explanation={side.confidence_explanation} />

      <div className="space-y-1">
        <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Diagnosis
        </h5>
        <p className="text-sm text-slate-800 dark:text-slate-200 leading-relaxed">{side.diagnosis}</p>
      </div>

      <div className="space-y-1">
        <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Root Cause
        </h5>
        <p className="text-sm font-medium text-slate-900 dark:text-white leading-relaxed">{side.root_cause}</p>
      </div>

      <div className="space-y-2">
        <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Recommended Steps
        </h5>
        <ol className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
          {side.recommended_steps.map((s, idx) => (
            <li
              key={idx}
              className="rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200/70 dark:border-slate-800 p-2.5"
            >
              <span className="font-semibold text-slate-900 dark:text-slate-100">
                {idx + 1}. {s.step}
              </span>
              {s.rationale && <p className="text-slate-500 dark:text-slate-400 mt-0.5">{s.rationale}</p>}
            </li>
          ))}
        </ol>
      </div>

      <div className="text-[11px] font-mono text-slate-400 pt-2 border-t border-slate-200 dark:border-slate-800">
        Model: {side.model_used}
      </div>
    </div>
  );
}

export function BeforeAfterPanel({ comparison }: { comparison: MemoryComparisonResponse }) {
  return (
    <div className="space-y-6">
      {/* Memory Impact Summary Banner */}
      <div className="rounded-2xl border border-brand-500/30 bg-white dark:bg-slate-900 p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-brand-500/15 text-brand-500 flex items-center justify-center">
              <GitCompare className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                Before Memory vs. After Memory Analysis
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Side-by-side comparison showing how Hindsight persistent memory shapes root-cause prioritization.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <span className="px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 font-semibold">
              Retrieved Memories: {comparison.retrieved_memory_count}
            </span>
            <span
              className={`px-3 py-1.5 rounded-xl font-semibold border ${
                comparison.hindsight_connected
                  ? 'bg-emerald-500/10 text-emerald-500 border-emerald-500/30'
                  : 'bg-amber-500/10 text-amber-500 border-amber-500/30'
              }`}
            >
              {comparison.hindsight_connected ? 'Hindsight Live' : 'Hindsight Unavailable'}
            </span>
          </div>
        </div>

        {comparison.hindsight_error && (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-700 dark:text-amber-300 flex items-start gap-2">
            <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{comparison.hindsight_error}</span>
          </div>
        )}

        <div className="rounded-xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 p-4 text-sm text-slate-800 dark:text-slate-200">
          <strong className="text-brand-600 dark:text-brand-400">How Memory Influenced This Diagnosis: </strong>
          {comparison.memory_influence_explanation}
        </div>

        {comparison.historical_outcomes.length > 0 && (
          <div className="space-y-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Historical Incidents & Outcomes Used
            </h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {comparison.historical_outcomes.map((item, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1 bg-slate-50 dark:bg-slate-950/50"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">
                      {item.incident_id || `Memory #${idx + 1}`}
                    </span>
                    {item.solution_worked === true && (
                      <span className="inline-flex items-center gap-1 text-emerald-500 font-semibold">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Worked
                      </span>
                    )}
                    {item.solution_worked === false && (
                      <span className="inline-flex items-center gap-1 text-rose-500 font-semibold">
                        <XCircle className="w-3.5 h-3.5" /> Failed
                      </span>
                    )}
                  </div>
                  {item.title && <p className="font-medium text-slate-700 dark:text-slate-300">{item.title}</p>}
                  <p className="text-slate-600 dark:text-slate-400">
                    {item.actual_resolution || item.text}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Side-by-side Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SideCard
          title="Without Hindsight (Stateless LLM)"
          subtitle="Generic diagnosis from current error logs only — zero historical context"
          side={comparison.without_hindsight}
          accent="neutral"
        />
        <SideCard
          title="With Hindsight (Memory-Augmented)"
          subtitle="Context-aware diagnosis grounded in recalled incidents & confirmed resolutions"
          side={comparison.with_hindsight}
          accent="hindsight"
        />
      </div>
    </div>
  );
}
