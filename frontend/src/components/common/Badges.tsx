import { AlertTriangle, CheckCircle2, Clock, HelpCircle, Loader2, ShieldAlert, XCircle } from 'lucide-react';
import type { ResolutionStatus, SeverityLevel } from '../../types';

export function SeverityBadge({ severity }: { severity: SeverityLevel }) {
  const styles: Record<SeverityLevel, string> = {
    critical: 'bg-rose-500/15 text-rose-500 border-rose-500/30',
    high: 'bg-orange-500/15 text-orange-500 border-orange-500/30',
    medium: 'bg-amber-500/15 text-amber-500 border-amber-500/30',
    low: 'bg-sky-500/15 text-sky-500 border-sky-500/30',
  };

  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase tracking-wide border ${styles[severity] || styles.medium}`}
    >
      <AlertTriangle className="w-3 h-3" />
      {severity}
    </span>
  );
}

export function StatusBadge({ status, worked }: { status: ResolutionStatus; worked?: boolean | null }) {
  if (status === 'resolved' || worked === true) {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-500 border border-emerald-500/30">
        <CheckCircle2 className="w-3 h-3" />
        Resolved
      </span>
    );
  }
  if (status === 'failed' || worked === false) {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-500/15 text-rose-500 border border-rose-500/30">
        <XCircle className="w-3 h-3" />
        Fix Failed
      </span>
    );
  }
  if (status === 'investigating') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-500 border border-amber-500/30">
        <Clock className="w-3 h-3" />
        Investigating
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-500/15 text-slate-400 border border-slate-500/30">
      <HelpCircle className="w-3 h-3" />
      Open
    </span>
  );
}

export function ConfidenceMeter({ score, explanation }: { score: number; explanation?: string }) {
  const clamped = Math.max(0, Math.min(100, score));
  const color =
    clamped >= 80 ? 'bg-emerald-500' : clamped >= 55 ? 'bg-amber-500' : 'bg-rose-500';

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs font-medium">
        <span className="text-slate-600 dark:text-slate-400">AI Confidence</span>
        <span className="font-mono font-semibold text-slate-900 dark:text-slate-100">{clamped}%</span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
      {explanation && (
        <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{explanation}</p>
      )}
    </div>
  );
}

export function LoadingSpinner({ label = 'Loading...' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2.5 py-8 text-sm text-slate-500 dark:text-slate-400">
      <Loader2 className="w-5 h-5 animate-spin text-brand-500" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorBanner({
  title = 'Action Failed',
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 flex items-start justify-between gap-4"
    >
      <div className="flex items-start gap-3">
        <ShieldAlert className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
        <div>
          <h4 className="text-sm font-semibold text-rose-600 dark:text-rose-400">{title}</h4>
          <p className="text-xs text-rose-700/90 dark:text-rose-300/90 mt-1 break-words">{message}</p>
        </div>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-500 text-white hover:bg-rose-600 shrink-0"
        >
          Retry
        </button>
      )}
    </div>
  );
}
