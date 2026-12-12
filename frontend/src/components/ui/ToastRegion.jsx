import React from "react";
import { AlertCircle, CheckCircle2, X } from "lucide-react";

export default function ToastRegion({ notice, onDismiss }) {
  if (!notice?.text) return null;
  const isError = notice.type === "error";

  return (
    <div className="hm-toast-region" aria-live="polite" role="status">
      <div
        className="hm-toast"
        style={{
          borderLeftColor: isError ? "var(--hm-danger)" : "var(--hm-success)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          {isError ? (
            <AlertCircle size={16} style={{ color: "var(--hm-danger)", flexShrink: 0 }} />
          ) : (
            <CheckCircle2 size={16} style={{ color: "var(--hm-success)", flexShrink: 0 }} />
          )}
          <span>{notice.text}</span>
        </div>
        <button
          type="button"
          className="hm-btn-icon"
          onClick={onDismiss}
          aria-label="Dismiss notification"
          style={{ width: "28px", height: "28px" }}
        >
          <X size={14} />
        </button>
      </div>
    </div>
  );
}
