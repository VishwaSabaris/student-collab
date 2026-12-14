import React, { useEffect, useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { apiRequest } from "../api";

export default function AdminPanel({ token, currentUser, onHackathonsChanged }) {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [hackathons, setHackathons] = useState([]);
  const [posts, setPosts] = useState([]);
  const [verifications, setVerifications] = useState([]);
  const [reports, setReports] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const [newHack, setNewHack] = useState({
    title: "",
    description: "",
    platform: "manual",
    application_url: "",
    mode: "online",
  });

  const loadAdminData = async () => {
    setLoading(true);
    setError("");
    try {
      const [st, us, hk, ps, ver, rep] = await Promise.all([
        apiRequest("/api/v1/admin/stats", { token }),
        apiRequest("/api/v1/admin/users?limit=50", { token }),
        apiRequest("/api/v1/admin/hackathons?limit=50", { token }),
        apiRequest("/api/v1/admin/community/posts?limit=50", { token }),
        apiRequest("/api/v1/admin/verifications", { token }),
        apiRequest("/api/v1/admin/community/reports", { token }),
      ]);
      setStats(st);
      setUsers(us.items || []);
      setHackathons(hk.items || []);
      setPosts(ps.items || []);
      setVerifications(ver || []);
      setReports(rep || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token && currentUser?.is_admin) loadAdminData();
  }, [token]);

  const toggleUserActive = async (u) => {
    try {
      const updated = await apiRequest(`/api/v1/admin/users/${u.id}`, {
        method: "PATCH",
        body: { is_active: !u.is_active },
        token,
      });
      setUsers(users.map((item) => (item.id === u.id ? updated : item)));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleReviewIdentity = async (userId, status) => {
    try {
      await apiRequest(`/api/v1/admin/verifications/${userId}`, {
        method: "PATCH",
        token,
        body: { status, notes: `Reviewed by ${currentUser.email}` },
      });
      setVerifications(
        verifications.map((v) =>
          v.user_id === userId ? { ...v, identity_review_status: status } : v
        )
      );
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateHackathon = async (e) => {
    e.preventDefault();
    try {
      const created = await apiRequest("/api/v1/hackathons", {
        method: "POST",
        body: newHack,
        token,
      });
      setHackathons([created, ...hackathons]);
      setNewHack({ title: "", description: "", platform: "manual", application_url: "", mode: "online" });
    } catch (err) {
      setError(err.message);
    }
  };

  const handleHackathonAction = async (id, action) => {
    try {
      if (action === "delete") {
        await apiRequest(`/api/v1/hackathons/${id}`, { method: "DELETE", token });
        setHackathons(hackathons.filter((h) => h.id !== id));
      } else {
        const updated = await apiRequest(`/api/v1/hackathons/${id}/${action}`, {
          method: "PATCH",
          token,
        });
        setHackathons(hackathons.map((h) => (h.id === id ? updated : h)));
      }
      if (onHackathonsChanged) onHackathonsChanged();
    } catch (err) {
      setError(err.message);
    }
  };

  const togglePostHidden = async (post) => {
    try {
      const updated = await apiRequest(`/api/v1/admin/community/posts/${post.id}/moderate`, {
        method: "PATCH",
        body: { is_hidden: !post.is_hidden },
        token,
      });
      setPosts(posts.map((p) => (p.id === post.id ? updated : p)));
    } catch (err) {
      setError(err.message);
    }
  };

  if (!currentUser?.is_admin) {
    return (
      <div className="hm-card" style={{ borderColor: "var(--hm-danger)", color: "var(--hm-danger)" }}>
        Administrator privileges are required to access this console.
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      <div className="hm-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <ShieldCheck size={24} strokeWidth={1.75} style={{ color: "var(--hm-primary)" }} />
          <div>
            <h1 className="hm-page-title">Administration Console</h1>
            <span className="hm-text-secondary">
              User governance, verification reviews, hackathons, and moderation
            </span>
          </div>
        </div>
        <button type="button" className="hm-btn-secondary" onClick={loadAdminData}>
          <RefreshCw size={14} strokeWidth={1.75} /> Refresh
        </button>
      </div>

      {error && <div className="hm-card" style={{ borderColor: "var(--hm-danger)", color: "var(--hm-danger)" }}>{error}</div>}

      {loading ? (
        <p className="hm-text-secondary">Loading admin data...</p>
      ) : (
        <>
          {stats && (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "12px" }}>
              <div className="hm-card"><div style={{ fontSize: "22px", fontWeight: 700 }}>{stats.total_users}</div><div className="hm-text-secondary">Total Users ({stats.active_users} active)</div></div>
              <div className="hm-card"><div style={{ fontSize: "22px", fontWeight: 700 }}>{stats.published_hackathons}/{stats.total_hackathons}</div><div className="hm-text-secondary">Published Hackathons</div></div>
              <div className="hm-card"><div style={{ fontSize: "22px", fontWeight: 700 }}>{stats.total_teams}</div><div className="hm-text-secondary">Active Teams</div></div>
              <div className="hm-card"><div style={{ fontSize: "22px", fontWeight: 700 }}>{stats.total_posts}</div><div className="hm-text-secondary">Community Posts</div></div>
            </div>
          )}

          <div className="hm-card">
            <h2 className="hm-section-title" style={{ marginBottom: "10px" }}>Identity Verification Queue ({verifications.length})</h2>
            {verifications.length === 0 ? (
              <p className="hm-text-secondary">No verification requests.</p>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                {verifications.map((v) => (
                  <div key={v.user_id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "10px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}>
                    <div>
                      <strong>{v.full_name}</strong> <span className="hm-badge">{v.identity_review_status}</span>
                      <div className="hm-text-secondary">
                        {v.college || "No college"} • Email verified: {String(v.college_email_verified)} • GitHub verified: {String(v.github_verified)}
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: "6px" }}>
                      <button type="button" className="hm-btn-primary" onClick={() => handleReviewIdentity(v.user_id, "approved")}>Approve</button>
                      <button type="button" className="hm-btn-secondary" onClick={() => handleReviewIdentity(v.user_id, "rejected")}>Reject</button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="hm-card">
            <h2 className="hm-section-title" style={{ marginBottom: "10px" }}>Users ({users.length})</h2>
            <div style={{ display: "flex", flexDirection: "column", gap: "8px", maxHeight: "240px", overflowY: "auto" }}>
              {users.map((u) => (
                <div key={u.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 10px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}>
                  <div>
                    <strong>{u.full_name || u.email}</strong> <span className="hm-text-secondary">({u.email})</span>
                    {u.is_admin && <span className="hm-badge" style={{ marginLeft: "8px" }}>Admin</span>}
                  </div>
                  <button type="button" disabled={u.id === currentUser.id} onClick={() => toggleUserActive(u)} className="hm-btn-secondary">
                    {u.is_active ? "Deactivate" : "Activate"}
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="hm-card">
            <h2 className="hm-section-title" style={{ marginBottom: "10px" }}>Hackathons ({hackathons.length})</h2>
            <form onSubmit={handleCreateHackathon} style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "12px" }}>
              <input type="text" required placeholder="Title" value={newHack.title} onChange={(e) => setNewHack({ ...newHack, title: e.target.value })} className="hm-input" style={{ flex: 2, minWidth: "160px" }} />
              <input type="url" required placeholder="Application URL" value={newHack.application_url} onChange={(e) => setNewHack({ ...newHack, application_url: e.target.value })} className="hm-input" style={{ flex: 2, minWidth: "180px" }} />
              <select value={newHack.mode} onChange={(e) => setNewHack({ ...newHack, mode: e.target.value })} className="hm-input" style={{ flex: 1, minWidth: "100px" }}>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
                <option value="hybrid">Hybrid</option>
              </select>
              <button type="submit" className="hm-btn-primary">Create Draft</button>
            </form>
            <div style={{ display: "flex", flexDirection: "column", gap: "8px", maxHeight: "240px", overflowY: "auto" }}>
              {hackathons.map((h) => (
                <div key={h.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 10px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}>
                  <div><strong>{h.title}</strong> <span className="hm-badge">{h.status}</span></div>
                  <div style={{ display: "flex", gap: "6px" }}>
                    {h.status === "draft" && <button type="button" className="hm-btn-primary" onClick={() => handleHackathonAction(h.id, "publish")}>Publish</button>}
                    {h.status !== "archived" && <button type="button" className="hm-btn-secondary" onClick={() => handleHackathonAction(h.id, "archive")}>Archive</button>}
                    <button type="button" className="hm-btn-danger" onClick={() => handleHackathonAction(h.id, "delete")}>Delete</button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="hm-card">
            <h2 className="hm-section-title" style={{ marginBottom: "10px" }}>Community Moderation ({posts.length}) • Reports ({reports.length})</h2>
            <div style={{ display: "flex", flexDirection: "column", gap: "8px", maxHeight: "220px", overflowY: "auto" }}>
              {posts.map((p) => (
                <div key={p.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 10px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}>
                  <div><strong>{p.title}</strong> <span className="hm-badge">{p.is_hidden ? "Hidden" : "Visible"}</span></div>
                  <button type="button" className="hm-btn-secondary" onClick={() => togglePostHidden(p)}>
                    {p.is_hidden ? "Unhide" : "Hide"}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
