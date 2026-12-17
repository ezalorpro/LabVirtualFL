import type { ReactNode } from "react";

export function LoadingState({ label, compact = false }: { label: string; compact?: boolean }) {
  return (
    <p
      className={compact ? "loading-state loading-state-compact" : "loading-state"}
      role="status"
    >
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </p>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty-state">
      <p className="empty-state-title">{title}</p>
      {children ? <p className="empty-state-body">{children}</p> : null}
    </div>
  );
}

export function ErrorBanner({
  message,
  onRetry,
  retryLabel = "Reintentar",
}: {
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
}) {
  return (
    <div className="error error-banner" role="alert">
      <p>{message}</p>
      {onRetry ? (
        <button type="button" onClick={onRetry}>
          {retryLabel}
        </button>
      ) : null}
    </div>
  );
}
