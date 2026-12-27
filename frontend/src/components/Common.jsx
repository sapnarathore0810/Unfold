export function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <div className="page-header">
      <div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1>{description && <p>{description}</p>}</div>
      {actions && <div className="page-actions">{actions}</div>}
    </div>
  );
}

export function LoadingState({ label = "Loading…" }) {
  return <div className="state-panel"><span className="spinner" />{label}</div>;
}

export function ErrorState({ error }) {
  return <div className="error-panel" role="alert">{error}</div>;
}

export function EmptyState({ title, text, action }) {
  return <div className="empty-state"><h3>{title}</h3><p>{text}</p>{action}</div>;
}

export function StatusBadge({ value }) {
  const normalized = String(value || "unknown").toLowerCase();
  const labels = {
    needs_review: "Needs review",
    not_reviewed: "Not reviewed",
    processed: "Processed",
  };
  return <span className={`status-badge ${normalized.replaceAll("_", "-")}`}><span className="status-dot"/>{labels[normalized] || value || "Unknown"}</span>;
}
