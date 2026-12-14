// A handful of small, dependency-free presentational components reused
// throughout the app. Styling lives in index.css.

import { label } from "../constants";
import { slug } from "../utils/format";

export function Badge({ value, kind = "status" }) {
  if (value == null) return <span className="badge badge-muted">—</span>;
  return <span className={`badge badge-${kind}-${slug(value)}`}>{label(value)}</span>;
}

export function StatCard({ title, value, accent = "default" }) {
  return (
    <div className={`stat-card stat-${accent}`}>
      <span className="stat-value">{value}</span>
      <span className="stat-title">{title}</span>
    </div>
  );
}

export function Spinner({ label: text = "Loading…" }) {
  return (
    <div className="spinner-wrap">
      <span className="spinner" aria-hidden="true" />
      <span>{text}</span>
    </div>
  );
}

export function ErrorAlert({ message, onDismiss }) {
  if (!message) return null;
  return (
    <div className="alert alert-error" role="alert">
      <span>{message}</span>
      {onDismiss && (
        <button type="button" className="alert-close" onClick={onDismiss} aria-label="Dismiss">
          ×
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, hint }) {
  return (
    <div className="empty-state">
      <p className="empty-title">{title}</p>
      {hint && <p className="empty-hint">{hint}</p>}
    </div>
  );
}

export function Pagination({ page, pages, total, onChange }) {
  if (!pages || pages <= 1) {
    return <p className="pagination-total">{total} result{total === 1 ? "" : "s"}</p>;
  }
  return (
    <div className="pagination">
      <button
        type="button"
        className="btn btn-ghost"
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
      >
        ← Prev
      </button>
      <span className="pagination-info">
        Page {page} of {pages} · {total} result{total === 1 ? "" : "s"}
      </span>
      <button
        type="button"
        className="btn btn-ghost"
        disabled={page >= pages}
        onClick={() => onChange(page + 1)}
      >
        Next →
      </button>
    </div>
  );
}

export function Field({ label: text, hint, children }) {
  return (
    <label className="field">
      <span className="field-label">{text}</span>
      {children}
      {hint && <span className="field-hint">{hint}</span>}
    </label>
  );
}
