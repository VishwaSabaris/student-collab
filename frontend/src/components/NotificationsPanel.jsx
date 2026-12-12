import React, { useEffect, useState } from "react";
import { Bell, Check, CheckCheck, Settings } from "lucide-react";
import { apiRequest } from "../api";
import { EmptyState, LoadingSkeleton, Pagination } from "./ui/SharedUI";

export default function NotificationsPanel({ token, onUnreadChange }) {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [unreadCount, setUnreadCount] = useState(0);
  const [offset, setOffset] = useState(0);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [prefs, setPrefs] = useState(null);
  const [showPrefs, setShowPrefs] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const limit = 15;

  const loadNotifications = async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset),
        unread_only: String(unreadOnly),
      });
      const [listRes, prefRes] = await Promise.all([
        apiRequest(`/api/v1/notifications?${params.toString()}`, { token }),
        apiRequest("/api/v1/notifications/preferences", { token }),
      ]);
      setItems(listRes.items || []);
      setTotal(listRes.total || 0);
      setUnreadCount(listRes.unread_count || 0);
      setPrefs(prefRes);
      if (onUnreadChange) onUnreadChange(listRes.unread_count || 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) loadNotifications();
  }, [token, offset, unreadOnly]);

  const handleMarkRead = async (id) => {
    try {
      const updated = await apiRequest(`/api/v1/notifications/${id}/read`, {
        method: "PATCH",
        token,
      });
      setItems(items.map((n) => (n.id === id ? updated : n)));
      const nextUnread = Math.max(0, unreadCount - 1);
      setUnreadCount(nextUnread);
      if (onUnreadChange) onUnreadChange(nextUnread);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await apiRequest("/api/v1/notifications/read-all", { method: "POST", token });
      setItems(items.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
      if (onUnreadChange) onUnreadChange(0);
    } catch (err) {
      setError(err.message);
    }
  };

  const togglePref = async (key) => {
    if (!prefs) return;
    try {
      const updated = await apiRequest("/api/v1/notifications/preferences", {
        method: "PUT",
        token,
        body: { [key]: !prefs[key] },
      });
      setPrefs(updated);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      <div className="hm-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <Bell size={22} strokeWidth={1.75} style={{ color: "var(--hm-primary)" }} />
          <div>
            <h1 className="hm-page-title">Notifications</h1>
            <span className="hm-text-secondary">{unreadCount} unread notification(s)</span>
          </div>
        </div>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button
            type="button"
            className={unreadOnly ? "hm-btn-primary" : "hm-btn-secondary"}
            onClick={() => {
              setUnreadOnly(!unreadOnly);
              setOffset(0);
            }}
          >
            {unreadOnly ? "All" : "Unread"}
          </button>
          <button
            type="button"
            className="hm-btn-secondary"
            onClick={() => setShowPrefs(!showPrefs)}
          >
            <Settings size={15} strokeWidth={1.75} /> Preferences
          </button>
          <button
            type="button"
            className="hm-btn-outline-blue"
            disabled={unreadCount === 0}
            onClick={handleMarkAllRead}
          >
            <CheckCheck size={15} strokeWidth={1.75} /> Mark all read
          </button>
        </div>
      </div>

      {showPrefs && prefs && (
        <div className="hm-card" style={{ display: "flex", gap: "18px", flexWrap: "wrap", alignItems: "center" }}>
          <strong style={{ fontSize: "13px" }}>Notification Preferences:</strong>
          {[
            ["team_events", "Team & Invites"],
            ["community_events", "Community"],
            ["hackathon_deadlines", "Deadline Reminders"],
            ["recommendations", "Recommendations"],
          ].map(([key, label]) => (
            <label key={key} style={{ display: "flex", alignItems: "center", gap: "6px", fontSize: "13px", cursor: "pointer" }}>
              <input type="checkbox" checked={Boolean(prefs[key])} onChange={() => togglePref(key)} />
              {label}
            </label>
          ))}
        </div>
      )}

      {error && <div className="hm-card" style={{ borderColor: "var(--hm-danger)", color: "var(--hm-danger)" }}>{error}</div>}

      {loading ? (
        <LoadingSkeleton count={4} height={76} />
      ) : items.length === 0 ? (
        <EmptyState
          title="No notifications"
          description={unreadOnly ? "You have read all your notifications." : "Updates on invitations, messages, and deadlines will appear here."}
        />
      ) : (
        <div className="hm-card-flush">
          {items.map((n, idx) => (
            <div
              key={n.id}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "12px",
                padding: "14px 16px",
                backgroundColor: n.is_read ? "var(--hm-card)" : "var(--hm-badge-bg)",
                borderBottom: idx < items.length - 1 ? "1px solid var(--hm-divider)" : "none",
              }}
            >
              <div style={{ display: "flex", gap: "12px", alignItems: "flex-start" }}>
                <div
                  style={{
                    width: "8px",
                    height: "8px",
                    borderRadius: "50%",
                    marginTop: "6px",
                    backgroundColor: n.is_read ? "transparent" : "var(--hm-primary)",
                    flexShrink: 0,
                  }}
                />
                <div>
                  <div style={{ fontWeight: n.is_read ? 500 : 600, fontSize: "14px" }}>{n.title}</div>
                  <div style={{ fontSize: "13px", color: "var(--hm-text-secondary)", margin: "2px 0" }}>{n.message}</div>
                  <div className="hm-text-secondary">
                    {n.notification_type.replaceAll("_", " ")} • {new Date(n.created_at).toLocaleString()}
                  </div>
                </div>
              </div>
              {!n.is_read && (
                <button type="button" className="hm-btn-secondary" onClick={() => handleMarkRead(n.id)}>
                  <Check size={14} strokeWidth={2} /> Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
      <Pagination total={total} limit={limit} offset={offset} onPageChange={setOffset} />
    </div>
  );
}
