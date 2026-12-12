import React, { useEffect, useState } from "react";
import {
  Flag,
  MessageCircle,
  Search,
  Send,
  Sparkles,
  ThumbsUp,
  Trash2,
} from "lucide-react";
import { apiRequest } from "../api";
import ModalDialog from "./ui/ModalDialog";
import { Avatar, EmptyState, LoadingSkeleton, Pagination } from "./ui/SharedUI";

export default function CommunityPanel({ token, currentUser }) {
  const [posts, setPosts] = useState([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [newPost, setNewPost] = useState({ title: "", content: "", category: "discussion" });
  const [activePostId, setActivePostId] = useState(null);
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");
  const [submittingPost, setSubmittingPost] = useState(false);
  const [pendingReactIds, setPendingReactIds] = useState({});
  const [reportingPostId, setReportingPostId] = useState(null);
  const [reportReason, setReportReason] = useState("");
  const [submittingReport, setSubmittingReport] = useState(false);
  const limit = 10;

  const loadPosts = async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
      if (category) params.set("category", category);
      if (search.trim()) params.set("search", search.trim());
      const res = await apiRequest(`/api/v1/community/posts?${params.toString()}`, { token });
      setPosts(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) loadPosts();
  }, [token, category, offset]);

  const loadComments = async (postId) => {
    setActivePostId(postId);
    try {
      const data = await apiRequest(`/api/v1/community/posts/${postId}/comments`, { token });
      setComments(data || []);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreatePost = async (e) => {
    e.preventDefault();
    setError("");
    setSubmittingPost(true);
    try {
      const created = await apiRequest("/api/v1/community/posts", {
        method: "POST",
        body: newPost,
        token,
      });
      setPosts([created, ...posts]);
      setTotal(total + 1);
      setNewPost({ title: "", content: "", category: "discussion" });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmittingPost(false);
    }
  };

  const handleDeletePost = async (postId) => {
    try {
      await apiRequest(`/api/v1/community/posts/${postId}`, { method: "DELETE", token });
      setPosts(posts.filter((p) => p.id !== postId));
      setTotal(Math.max(0, total - 1));
      if (activePostId === postId) setActivePostId(null);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleReact = async (post, reactionType) => {
    if (pendingReactIds[post.id]) return;
    setPendingReactIds((prev) => ({ ...prev, [post.id]: true }));
    try {
      if (post.user_reaction === reactionType) {
        await apiRequest(`/api/v1/community/posts/${post.id}/react`, {
          method: "DELETE",
          token,
        });
        setPosts(
          posts.map((p) =>
            p.id === post.id
              ? { ...p, user_reaction: null, reaction_count: Math.max(0, p.reaction_count - 1) }
              : p
          )
        );
      } else {
        await apiRequest(`/api/v1/community/posts/${post.id}/react`, {
          method: "POST",
          token,
          body: { reaction_type: reactionType },
        });
        setPosts(
          posts.map((p) =>
            p.id === post.id
              ? {
                  ...p,
                  user_reaction: reactionType,
                  reaction_count: p.user_reaction ? p.reaction_count : p.reaction_count + 1,
                }
              : p
          )
        );
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setPendingReactIds((prev) => ({ ...prev, [post.id]: false }));
    }
  };

  const handleReportSubmit = async (e) => {
    e.preventDefault();
    if (!reportingPostId || reportReason.trim().length < 3) return;
    setSubmittingReport(true);
    try {
      const res = await apiRequest(`/api/v1/community/posts/${reportingPostId}/report`, {
        method: "POST",
        token,
        body: { reason: reportReason.trim() },
      });
      setNotice(res.detail);
      setReportingPostId(null);
      setReportReason("");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmittingReport(false);
    }
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!commentText.trim() || !activePostId) return;
    try {
      const created = await apiRequest(`/api/v1/community/posts/${activePostId}/comments`, {
        method: "POST",
        body: { content: commentText.trim() },
        token,
      });
      setComments([...comments, created]);
      setCommentText("");
      setPosts(
        posts.map((p) =>
          p.id === activePostId ? { ...p, comment_count: p.comment_count + 1 } : p
        )
      );
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteComment = async (commentId) => {
    try {
      await apiRequest(`/api/v1/community/comments/${commentId}`, { method: "DELETE", token });
      setComments(comments.filter((c) => c.id !== commentId));
      setPosts(
        posts.map((p) =>
          p.id === activePostId
            ? { ...p, comment_count: Math.max(0, p.comment_count - 1) }
            : p
        )
      );
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      {/* LinkedIn-style Post Composer Card */}
      <form onSubmit={handleCreatePost} className="hm-card">
        <div style={{ display: "flex", gap: "12px", alignItems: "center", marginBottom: "10px" }}>
          <Avatar name={currentUser?.full_name} src={currentUser?.avatar_url} size={44} />
          <input
            type="text"
            required
            minLength={3}
            placeholder="Start a post — share a project, hackathon update, or teammate search..."
            value={newPost.title}
            onChange={(e) => setNewPost({ ...newPost, title: e.target.value })}
            className="hm-input"
            style={{ borderRadius: "24px", padding: "10px 16px" }}
          />
        </div>
        <textarea
          required
          minLength={3}
          rows={2}
          placeholder="Add details, links, or questions..."
          value={newPost.content}
          onChange={(e) => setNewPost({ ...newPost, content: e.target.value })}
          className="hm-input"
          style={{ marginBottom: "10px" }}
        />
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
          <select
            value={newPost.category}
            onChange={(e) => setNewPost({ ...newPost, category: e.target.value })}
            className="hm-input"
            style={{ width: "auto" }}
          >
            <option value="discussion">Discussion</option>
            <option value="team_search">Team Search</option>
            <option value="showcase">Project Showcase</option>
            <option value="learning_update">Learning Update</option>
            <option value="announcement">Hackathon Announcement</option>
            <option value="help">Help & Q/A</option>
          </select>
          <button type="submit" disabled={submittingPost} className="hm-btn-primary">
            <Send size={14} strokeWidth={1.75} /> {submittingPost ? "Posting..." : "Post"}
          </button>
        </div>
      </form>

      {/* Filter & Search Bar */}
      <div className="hm-card" style={{ display: "flex", gap: "8px", flexWrap: "wrap", padding: "12px" }}>
        <div style={{ position: "relative", flex: 2, minWidth: "180px" }}>
          <Search size={15} strokeWidth={1.75} style={{ position: "absolute", left: "10px", top: "10px", color: "var(--hm-text-muted)" }} />
          <input
            type="text"
            placeholder="Search community feed..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && loadPosts()}
            className="hm-input"
            style={{ paddingLeft: "32px" }}
          />
        </div>
        <select
          value={category}
          onChange={(e) => {
            setCategory(e.target.value);
            setOffset(0);
          }}
          className="hm-input"
          style={{ flex: 1, minWidth: "140px" }}
        >
          <option value="">All Categories</option>
          <option value="discussion">Discussion</option>
          <option value="team_search">Team Search</option>
          <option value="showcase">Showcase</option>
          <option value="learning_update">Learning Update</option>
          <option value="announcement">Announcement</option>
          <option value="help">Help</option>
        </select>
        <button type="button" className="hm-btn-secondary" onClick={loadPosts}>Search</button>
      </div>

      {error && <div className="hm-card" style={{ borderColor: "var(--hm-danger)", color: "var(--hm-danger)" }}>{error}</div>}
      {notice && <div className="hm-card" style={{ borderColor: "var(--hm-success)", color: "var(--hm-success)" }}>{notice}</div>}

      {loading ? (
        <LoadingSkeleton count={3} height={140} />
      ) : posts.length === 0 ? (
        <EmptyState title="No posts yet" description="Share the first update with your HackMate network." />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
          {posts.map((post) => (
            <article key={post.id} className="hm-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "10px" }}>
                <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                  <Avatar name={post.author_name} size={42} />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: "14px" }}>{post.author_name}</div>
                    <div className="hm-text-secondary">
                      {new Date(post.created_at).toLocaleDateString()} • {post.category.replace("_", " ")}
                    </div>
                  </div>
                </div>
                <span className="hm-badge hm-badge-neutral">{post.category.replace("_", " ")}</span>
              </div>

              <h3 className="hm-card-title" style={{ marginBottom: "6px" }}>{post.title}</h3>
              <p style={{ margin: "0 0 12px", fontSize: "14px", color: "var(--hm-text)" }}>{post.content}</p>

              <hr className="hm-divider" />
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "6px" }}>
                <div style={{ display: "flex", gap: "4px" }}>
                  <button
                    type="button"
                    className="hm-btn-ghost"
                    style={post.user_reaction === "like" ? { color: "var(--hm-primary)" } : {}}
                    onClick={() => handleReact(post, "like")}
                  >
                    <ThumbsUp size={16} strokeWidth={1.75} /> Like ({post.reaction_count})
                  </button>
                  <button
                    type="button"
                    className="hm-btn-ghost"
                    style={post.user_reaction === "celebrate" ? { color: "var(--hm-primary)" } : {}}
                    onClick={() => handleReact(post, "celebrate")}
                  >
                    <Sparkles size={16} strokeWidth={1.75} /> Celebrate
                  </button>
                  <button
                    type="button"
                    className="hm-btn-ghost"
                    onClick={() =>
                      activePostId === post.id ? setActivePostId(null) : loadComments(post.id)
                    }
                  >
                    <MessageCircle size={16} strokeWidth={1.75} /> Comment ({post.comment_count})
                  </button>
                </div>

                <div style={{ display: "flex", gap: "4px" }}>
                  {post.author_id !== currentUser?.id && (
                    <button
                      type="button"
                      className="hm-btn-ghost"
                      onClick={() => {
                        setReportingPostId(post.id);
                        setReportReason("");
                      }}
                    >
                      <Flag size={15} strokeWidth={1.75} /> Report
                    </button>
                  )}
                  {(post.author_id === currentUser?.id || currentUser?.is_admin) && (
                    <button type="button" className="hm-btn-ghost" style={{ color: "var(--hm-danger)" }} onClick={() => handleDeletePost(post.id)}>
                      <Trash2 size={15} strokeWidth={1.75} /> Delete
                    </button>
                  )}
                </div>
              </div>

              {activePostId === post.id && (
                <div style={{ marginTop: "12px", paddingTop: "12px", borderTop: "1px solid var(--hm-divider)" }}>
                  {comments.map((c) => (
                    <div key={c.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px", padding: "8px 10px", backgroundColor: "var(--hm-surface)", borderRadius: "6px" }}>
                      <div style={{ fontSize: "13px" }}>
                        <strong>{c.author_name}</strong>: {c.content}
                      </div>
                      {(c.author_id === currentUser?.id || currentUser?.is_admin) && (
                        <button type="button" onClick={() => handleDeleteComment(c.id)} className="hm-btn-ghost" style={{ color: "var(--hm-danger)", padding: "2px 6px" }}>
                          <Trash2 size={14} strokeWidth={1.75} />
                        </button>
                      )}
                    </div>
                  ))}
                  <form onSubmit={handleAddComment} style={{ display: "flex", gap: "8px", marginTop: "8px" }}>
                    <input type="text" required placeholder="Add a comment..." value={commentText} onChange={(e) => setCommentText(e.target.value)} className="hm-input" style={{ borderRadius: "20px" }} />
                    <button type="submit" className="hm-btn-primary">Post</button>
                  </form>
                </div>
              )}
            </article>
          ))}
          <Pagination total={total} limit={limit} offset={offset} onPageChange={setOffset} />
        </div>
      )}

      <ModalDialog
        open={Boolean(reportingPostId)}
        title="Report Post"
        onClose={() => setReportingPostId(null)}
        maxWidth="440px"
      >
        <form onSubmit={handleReportSubmit}>
          <label className="hm-label">Reason for reporting</label>
          <textarea
            required
            minLength={3}
            rows={3}
            placeholder="Describe why this post violates community guidelines..."
            value={reportReason}
            onChange={(e) => setReportReason(e.target.value)}
            className="hm-input"
          />
          <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px", marginTop: "14px" }}>
            <button type="button" className="hm-btn-secondary" onClick={() => setReportingPostId(null)}>
              Cancel
            </button>
            <button type="submit" disabled={submittingReport} className="hm-btn-primary">
              {submittingReport ? "Submitting..." : "Submit Report"}
            </button>
          </div>
        </form>
      </ModalDialog>
    </div>
  );
}
