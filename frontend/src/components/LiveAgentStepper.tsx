import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  RefreshCw,
  Terminal,
  XCircle,
} from "lucide-react";

export interface StepItem {
  label: string;
  status: "running" | "done" | "error";
}

interface LiveAgentStepperProps {
  query: string;
  steps: StepItem[];
  isRunning: boolean;
  error?: string | null;
  onRetry?: () => void;
}

export default function LiveAgentStepper({
  query,
  steps,
  isRunning,
  error,
  onRetry,
}: LiveAgentStepperProps) {
  if (steps.length === 0 && !error && !isRunning) return null;

  return (
    <div className="mt-5 overflow-hidden rounded-xl border border-slate-800 bg-slate-900/95 text-left shadow-xl">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-2.5">
        <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
          <Terminal className="h-3.5 w-3.5 text-indigo-400" />
          <span>
            Live OAuth Research Agent —{" "}
            <span className="font-mono text-white">{query}</span>
          </span>
        </div>
        {isRunning && !error && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-500/15 px-2.5 py-0.5 text-[11px] font-medium text-indigo-300 ring-1 ring-indigo-500/30">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-indigo-400" />
            Streaming
          </span>
        )}
        {error && !isRunning && (
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-medium text-amber-300 ring-1 ring-amber-500/30">
            Action needed
          </span>
        )}
      </div>

      <div className="p-4 font-mono text-xs">
        <ul className="space-y-2.5">
          {steps.map((item, index) => (
            <li key={index} className="flex items-start gap-2.5">
              {item.status === "running" && (
                <Loader2 className="mt-0.5 h-3.5 w-3.5 shrink-0 animate-spin text-indigo-400" />
              )}
              {item.status === "done" && (
                <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
              )}
              {item.status === "error" && (
                <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
              )}
              <span
                className={
                  item.status === "error"
                    ? "text-rose-300"
                    : item.status === "done"
                      ? "text-slate-200"
                      : "text-indigo-200"
                }
              >
                {item.label}
              </span>
            </li>
          ))}
        </ul>

        {error && (
          <div className="mt-4 flex flex-col items-start justify-between gap-3 rounded-lg border border-amber-500/30 bg-amber-950/40 px-4 py-3 font-sans text-xs text-amber-100 sm:flex-row sm:items-center">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
              <div>
                <p className="font-semibold text-amber-50">
                  Guide generation paused
                </p>
                <p className="mt-0.5 leading-relaxed text-amber-200/90">
                  {error}
                </p>
              </div>
            </div>
            {onRetry && (
              <button
                type="button"
                onClick={onRetry}
                className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-500"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
