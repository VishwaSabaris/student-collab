import React from "react";
import { CheckCircle2, Circle, Sparkles } from "lucide-react";
import ModalDialog from "./ModalDialog";

export function Avatar({ name = "Student", src, size = 48 }) {
  const initials = (name || "S")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join("");

  if (src) {
    return (
      <img
        src={src}
        alt={name}
        className="hm-avatar"
        style={{ width: size, height: size, objectFit: "cover" }}
      />
    );
  }

  return (
    <div
      className="hm-avatar"
      style={{ width: size, height: size, fontSize: Math.max(12, Math.round(size * 0.36)) }}
      aria-label={name}
    >
      {initials || "S"}
    </div>
  );
}

export function SkillBadge({ name, category }) {
  return (
    <span className="hm-badge hm-badge-neutral" title={category || "Skill"}>
      {name}
    </span>
  );
}

export function VerificationBadge({ label, verified = false, status }) {
  const isApproved = verified || status === "approved" || status === "verified";
  return (
    <span className={`hm-badge ${isApproved ? "hm-badge-success" : "hm-badge-neutral"}`}>
      {isApproved ? (
        <CheckCircle2 size={13} strokeWidth={2} />
      ) : (
        <Circle size={12} strokeWidth={1.75} />
      )}
      {label}
    </span>
  );
}

export function CompatibilityScore({ score }) {
  const safeScore = Math.max(0, Math.min(100, Math.round(Number(score) || 0)));
  const color =
    safeScore >= 75
      ? "var(--hm-success)"
      : safeScore >= 50
        ? "var(--hm-primary)"
        : "var(--hm-warning)";
  return (
    <span
      className="hm-badge"
      style={{
        color,
        backgroundColor: "transparent",
        border: `1px solid ${color}`,
        fontWeight: 600,
      }}
    >
      <Sparkles size={12} strokeWidth={2} />
      {safeScore}% match
    </span>
  );
}

export function EmptyState({ title, description, actionLabel, onAction }) {
  return (
    <div className="hm-card" style={{ textAlign: "center", padding: "36px 20px" }}>
      <h3 className="hm-card-title" style={{ marginBottom: "6px" }}>
        {title}
      </h3>
      {description && (
        <p style={{ margin: "0 0 16px", fontSize: "14px", color: "var(--hm-text-secondary)" }}>
          {description}
        </p>
      )}
      {actionLabel && onAction && (
        <button type="button" className="hm-btn-primary" onClick={onAction}>
          {actionLabel}
        </button>
      )}
    </div>
  );
}

export function LoadingSkeleton({ count = 3, height = 100 }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      {Array.from({ length: count }).map((_, idx) => (
        <div key={idx} className="hm-skeleton" style={{ height: `${height}px` }} />
      ))}
    </div>
  );
}

export function Pagination({ total, limit, offset, onPageChange }) {
  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));
  if (total <= limit) return null;
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        marginTop: "16px",
        gap: "12px",
        flexWrap: "wrap",
      }}
    >
      <span className="hm-text-secondary">
        Showing {offset + 1}–{Math.min(offset + limit, total)} of {total}
      </span>
      <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
        <button
          type="button"
          className="hm-btn-secondary"
          disabled={offset === 0}
          onClick={() => onPageChange(Math.max(0, offset - limit))}
        >
          Previous
        </button>
        <span style={{ fontSize: "13px", fontWeight: 600 }}>
          {currentPage} / {totalPages}
        </span>
        <button
          type="button"
          className="hm-btn-secondary"
          disabled={offset + limit >= total}
          onClick={() => onPageChange(offset + limit)}
        >
          Next
        </button>
      </div>
    </div>
  );
}

export function ConfirmationDialog({
  open,
  title,
  message,
  confirmLabel = "Confirm",
  destructive = false,
  loading = false,
  onConfirm,
  onCancel,
}) {
  return (
    <ModalDialog open={open} title={title} onClose={onCancel} maxWidth="420px">
      <p style={{ margin: "0 0 20px", fontSize: "14px", color: "var(--hm-text-secondary)" }}>
        {message}
      </p>
      <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px" }}>
        <button type="button" className="hm-btn-secondary" disabled={loading} onClick={onCancel}>
          Cancel
        </button>
        <button
          type="button"
          className={destructive ? "hm-btn-danger" : "hm-btn-primary"}
          disabled={loading}
          onClick={onConfirm}
        >
          {loading ? "Working..." : confirmLabel}
        </button>
      </div>
    </ModalDialog>
  );
}
