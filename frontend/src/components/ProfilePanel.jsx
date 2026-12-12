import React, { useEffect, useState } from "react";
import {
  Award,
  BookOpen,
  Code2,
  ExternalLink,
  FolderGit2,
  MailCheck,
  Pencil,
  Plus,
  ShieldCheck,
  Trash2,
  Trophy,
} from "lucide-react";
import { apiRequest } from "../api";
import { Avatar, SkillBadge, VerificationBadge } from "./ui/SharedUI";

export default function ProfilePanel({ token, currentUser, onUserUpdated }) {
  const [editing, setEditing] = useState(false);
  const [profileForm, setProfileForm] = useState({
    full_name: currentUser?.full_name || "",
    headline: currentUser?.headline || "",
    avatar_url: currentUser?.avatar_url || "",
    cover_image_url: currentUser?.cover_image_url || "",
    college: currentUser?.college || "",
    department: currentUser?.department || "",
    year_of_study: currentUser?.year_of_study || 1,
    bio: currentUser?.bio || "",
    certifications: currentUser?.certifications || "",
    achievements: currentUser?.achievements || "",
    hackathon_participation: currentUser?.hackathon_participation || "",
    github_url: currentUser?.github_url || "",
    linkedin_url: currentUser?.linkedin_url || "",
  });
  const [skills, setSkills] = useState([]);
  const [interests, setInterests] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState({ type: "", text: "" });
  const [emailToken, setEmailToken] = useState("");
  const [capabilities, setCapabilities] = useState({
    email_verification_enabled: true,
    github_oauth_enabled: true,
  });

  const [newSkill, setNewSkill] = useState({
    name: "",
    category: "technical",
    proficiency: "intermediate",
  });
  const [newInterest, setNewInterest] = useState({ topic: "", status: "interested" });
  const [newProject, setNewProject] = useState({
    title: "",
    description: "",
    technologies: "",
    github_url: "",
    live_url: "",
  });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [sk, li, pr, caps] = await Promise.all([
        apiRequest("/api/v1/skills", { token }),
        apiRequest("/api/v1/learning-interests", { token }),
        apiRequest("/api/v1/projects", { token }),
        apiRequest("/api/v1/verification/status", { token }).catch(() => ({
          email_verification_enabled: false,
          github_oauth_enabled: false,
        })),
      ]);
      setSkills(sk || []);
      setInterests(li || []);
      setProjects(pr || []);
      if (caps) setCapabilities(caps);
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) loadAll();
  }, [token]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setFeedback({ type: "", text: "" });
    try {
      const payload = {
        full_name: profileForm.full_name.trim(),
        headline: profileForm.headline.trim() || null,
        avatar_url: profileForm.avatar_url.trim() || null,
        cover_image_url: profileForm.cover_image_url.trim() || null,
        college: profileForm.college.trim() || null,
        department: profileForm.department.trim() || null,
        year_of_study: Number(profileForm.year_of_study) || 1,
        bio: profileForm.bio.trim() || null,
        certifications: profileForm.certifications.trim() || null,
        achievements: profileForm.achievements.trim() || null,
        hackathon_participation: profileForm.hackathon_participation.trim() || null,
        github_url: profileForm.github_url.trim() || null,
        linkedin_url: profileForm.linkedin_url.trim() || null,
      };
      const method = currentUser.profileComplete ? "PUT" : "POST";
      const path = currentUser.profileComplete
        ? `/api/v1/profiles/${currentUser.id}`
        : "/api/v1/profiles";
      const saved = await apiRequest(path, { method, body: payload, token });
      onUserUpdated({
        ...currentUser,
        ...saved,
        profileComplete: true,
        skills: skills.map((s) => s.name),
      });
      setEditing(false);
      setFeedback({ type: "success", text: "Profile updated." });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleRequestEmailVerify = async () => {
    setFeedback({ type: "", text: "" });
    try {
      const res = await apiRequest("/api/v1/verification/email/request", {
        method: "POST",
        token,
      });
      setFeedback({ type: "success", text: res.detail });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleConfirmEmailVerify = async (e) => {
    e.preventDefault();
    setFeedback({ type: "", text: "" });
    try {
      const res = await apiRequest("/api/v1/verification/email/confirm", {
        method: "POST",
        token,
        body: { token: emailToken.trim() },
      });
      onUserUpdated({ ...currentUser, college_email_verified: true });
      setEmailToken("");
      setFeedback({ type: "success", text: res.detail });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleGitHubOAuth = async () => {
    setFeedback({ type: "", text: "" });
    try {
      const res = await apiRequest("/api/v1/verification/github/start", { token });
      window.location.href = res.authorization_url;
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleRequestIdentityReview = async () => {
    setFeedback({ type: "", text: "" });
    try {
      const res = await apiRequest("/api/v1/verification/identity/request", {
        method: "POST",
        token,
      });
      onUserUpdated({ ...currentUser, identity_review_status: "pending" });
      setFeedback({ type: "success", text: res.detail });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleAddSkill = async (e) => {
    e.preventDefault();
    if (!newSkill.name.trim()) return;
    try {
      const created = await apiRequest("/api/v1/skills", {
        method: "POST",
        body: { ...newSkill, name: newSkill.name.trim() },
        token,
      });
      const updated = [...skills, created];
      setSkills(updated);
      setNewSkill({ name: "", category: "technical", proficiency: "intermediate" });
      onUserUpdated({ ...currentUser, skills: updated.map((s) => s.name) });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleDeleteSkill = async (id) => {
    try {
      await apiRequest(`/api/v1/skills/${id}`, { method: "DELETE", token });
      const updated = skills.filter((s) => s.id !== id);
      setSkills(updated);
      onUserUpdated({ ...currentUser, skills: updated.map((s) => s.name) });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleAddInterest = async (e) => {
    e.preventDefault();
    if (!newInterest.topic.trim()) return;
    try {
      const created = await apiRequest("/api/v1/learning-interests", {
        method: "POST",
        body: { ...newInterest, topic: newInterest.topic.trim() },
        token,
      });
      setInterests([...interests, created]);
      setNewInterest({ topic: "", status: "interested" });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleDeleteInterest = async (id) => {
    try {
      await apiRequest(`/api/v1/learning-interests/${id}`, { method: "DELETE", token });
      setInterests(interests.filter((i) => i.id !== id));
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleAddProject = async (e) => {
    e.preventDefault();
    try {
      const created = await apiRequest("/api/v1/projects", {
        method: "POST",
        body: {
          title: newProject.title.trim(),
          description: newProject.description.trim(),
          technologies: newProject.technologies.trim(),
          github_url: newProject.github_url.trim() || null,
          live_url: newProject.live_url.trim() || null,
        },
        token,
      });
      setProjects([created, ...projects]);
      setNewProject({ title: "", description: "", technologies: "", github_url: "", live_url: "" });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleDeleteProject = async (id) => {
    try {
      await apiRequest(`/api/v1/projects/${id}`, { method: "DELETE", token });
      setProjects(projects.filter((p) => p.id !== id));
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      {/* LinkedIn-style Profile Header Card */}
      <div className="hm-card-flush">
        <div
          style={{
            height: "136px",
            backgroundColor: "var(--hm-primary-dark)",
            backgroundImage: currentUser.cover_image_url
              ? `url(${currentUser.cover_image_url})`
              : "linear-gradient(120deg, #003B73 0%, #0A66C2 100%)",
            backgroundSize: "cover",
            backgroundPosition: "center",
          }}
        />
        <div style={{ padding: "0 24px 20px" }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-end",
              marginTop: "-54px",
              marginBottom: "12px",
              flexWrap: "wrap",
              gap: "12px",
            }}
          >
            <div style={{ border: "4px solid var(--hm-card)", borderRadius: "50%" }}>
              <Avatar name={currentUser.full_name} src={currentUser.avatar_url} size={104} />
            </div>
            <button type="button" className="hm-btn-secondary" onClick={() => setEditing(!editing)}>
              <Pencil size={15} strokeWidth={1.75} />
              {editing ? "Close Editor" : "Edit Profile"}
            </button>
          </div>

          <h1 style={{ fontSize: "24px", fontWeight: 700, margin: "0 0 4px", lineHeight: 1.25 }}>
            {currentUser.full_name}
          </h1>
          <p style={{ fontSize: "14px", margin: "0 0 6px", color: "var(--hm-text)" }}>
            {currentUser.headline ||
              `${currentUser.department || "Student"} at ${currentUser.college || "University"}`}
          </p>
          <p className="hm-text-secondary" style={{ margin: "0 0 12px" }}>
            {currentUser.college || "College not set"} • Year {currentUser.year_of_study || 1} •{" "}
            {currentUser.email}
          </p>

          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "14px" }}>
            <VerificationBadge
              label={currentUser.college_email_verified ? "College Email Verified" : "Email Unverified"}
              verified={Boolean(currentUser.college_email_verified)}
            />
            <VerificationBadge
              label={
                currentUser.github_verified
                  ? `GitHub Verified (@${currentUser.github_username || "linked"})`
                  : "GitHub Unverified"
              }
              verified={Boolean(currentUser.github_verified)}
            />
            <VerificationBadge
              label={currentUser.linkedin_linked ? "LinkedIn profile linked" : "LinkedIn Not Linked"}
              verified={Boolean(currentUser.linkedin_linked)}
            />
            <VerificationBadge
              label={`Identity: ${currentUser.identity_review_status || "unsubmitted"}`}
              status={currentUser.identity_review_status}
            />
          </div>

          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            {currentUser.github_url && (
              <a
                href={currentUser.github_url}
                target="_blank"
                rel="noreferrer"
                className="hm-btn-secondary"
                style={{ textDecoration: "none" }}
              >
                GitHub <ExternalLink size={14} strokeWidth={1.75} />
              </a>
            )}
            {currentUser.linkedin_url && (
              <a
                href={currentUser.linkedin_url}
                target="_blank"
                rel="noreferrer"
                className="hm-btn-secondary"
                style={{ textDecoration: "none" }}
              >
                LinkedIn <ExternalLink size={14} strokeWidth={1.75} />
              </a>
            )}
            {!currentUser.college_email_verified && (
              <button
                type="button"
                className="hm-btn-outline-blue"
                disabled={!capabilities.email_verification_enabled}
                title={
                  capabilities.email_verification_enabled
                    ? "Send verification email"
                    : "SMTP is not configured on the server"
                }
                onClick={handleRequestEmailVerify}
              >
                <MailCheck size={15} strokeWidth={1.75} />{" "}
                {capabilities.email_verification_enabled
                  ? "Verify College Email"
                  : "Email Verification (SMTP Off)"}
              </button>
            )}
            {!currentUser.github_verified && (
              <button
                type="button"
                className="hm-btn-outline-blue"
                disabled={!capabilities.github_oauth_enabled}
                title={
                  capabilities.github_oauth_enabled
                    ? "Verify GitHub account ownership via OAuth"
                    : "GitHub OAuth is not configured on the server"
                }
                onClick={handleGitHubOAuth}
              >
                <Code2 size={15} strokeWidth={1.75} />{" "}
                {capabilities.github_oauth_enabled
                  ? "Verify GitHub (OAuth)"
                  : "GitHub OAuth (Unconfigured)"}
              </button>
            )}
            {currentUser.identity_review_status !== "approved" &&
              currentUser.identity_review_status !== "pending" && (
                <button type="button" className="hm-btn-primary" onClick={handleRequestIdentityReview}>
                  <ShieldCheck size={15} strokeWidth={1.75} /> Request ID Review
                </button>
              )}
          </div>

          {!currentUser.college_email_verified && (
            <form onSubmit={handleConfirmEmailVerify} style={{ display: "flex", gap: "8px", marginTop: "12px", maxWidth: "440px" }}>
              <input
                type="text"
                placeholder="Paste email verification token"
                value={emailToken}
                onChange={(e) => setEmailToken(e.target.value)}
                className="hm-input"
              />
              <button type="submit" className="hm-btn-primary">Confirm</button>
            </form>
          )}
        </div>
      </div>

      {feedback.text && (
        <div
          className="hm-card"
          style={{
            borderColor: feedback.type === "error" ? "var(--hm-danger)" : "var(--hm-success)",
            color: feedback.type === "error" ? "var(--hm-danger)" : "var(--hm-success)",
          }}
        >
          {feedback.text}
        </div>
      )}

      {/* Edit Profile Form */}
      {editing && (
        <form onSubmit={handleSaveProfile} className="hm-card">
          <h2 className="hm-section-title" style={{ marginBottom: "8px" }}>
            Edit Profile
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "12px" }}>
            <div>
              <label className="hm-label">Full Name</label>
              <input type="text" required value={profileForm.full_name} onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })} className="hm-input" />
            </div>
            <div>
              <label className="hm-label">Headline</label>
              <input type="text" placeholder="Full-Stack & ML Student" value={profileForm.headline} onChange={(e) => setProfileForm({ ...profileForm, headline: e.target.value })} className="hm-input" />
            </div>
            <div>
              <label className="hm-label">College / University</label>
              <input type="text" value={profileForm.college} onChange={(e) => setProfileForm({ ...profileForm, college: e.target.value })} className="hm-input" />
            </div>
            <div>
              <label className="hm-label">Department</label>
              <input type="text" value={profileForm.department} onChange={(e) => setProfileForm({ ...profileForm, department: e.target.value })} className="hm-input" />
            </div>
            <div>
              <label className="hm-label">Year of Study</label>
              <select value={profileForm.year_of_study} onChange={(e) => setProfileForm({ ...profileForm, year_of_study: e.target.value })} className="hm-input">
                <option value={1}>1st Year</option>
                <option value={2}>2nd Year</option>
                <option value={3}>3rd Year</option>
                <option value={4}>4th Year</option>
              </select>
            </div>
            <div>
              <label className="hm-label">Profile Photo URL</label>
              <input type="url" value={profileForm.avatar_url} onChange={(e) => setProfileForm({ ...profileForm, avatar_url: e.target.value })} className="hm-input" />
            </div>
            <div>
              <label className="hm-label">GitHub URL</label>
              <input type="url" value={profileForm.github_url} onChange={(e) => setProfileForm({ ...profileForm, github_url: e.target.value })} className="hm-input" />
            </div>
            <div>
              <label className="hm-label">LinkedIn URL</label>
              <input type="url" value={profileForm.linkedin_url} onChange={(e) => setProfileForm({ ...profileForm, linkedin_url: e.target.value })} className="hm-input" />
            </div>
          </div>

          <label className="hm-label">About</label>
          <textarea rows={3} value={profileForm.bio} onChange={(e) => setProfileForm({ ...profileForm, bio: e.target.value })} className="hm-input" />
          <label className="hm-label">Certifications</label>
          <textarea rows={2} value={profileForm.certifications} onChange={(e) => setProfileForm({ ...profileForm, certifications: e.target.value })} className="hm-input" />
          <label className="hm-label">Achievements</label>
          <textarea rows={2} value={profileForm.achievements} onChange={(e) => setProfileForm({ ...profileForm, achievements: e.target.value })} className="hm-input" />
          <label className="hm-label">Hackathon Participation</label>
          <textarea rows={2} value={profileForm.hackathon_participation} onChange={(e) => setProfileForm({ ...profileForm, hackathon_participation: e.target.value })} className="hm-input" />

          <div style={{ display: "flex", gap: "8px", marginTop: "14px" }}>
            <button type="submit" className="hm-btn-primary">Save Changes</button>
            <button type="button" className="hm-btn-secondary" onClick={() => setEditing(false)}>Cancel</button>
          </div>
        </form>
      )}

      {/* About, Certifications, Achievements */}
      <div className="hm-card">
        <h2 className="hm-section-title" style={{ marginBottom: "8px" }}>About</h2>
        <p style={{ margin: 0, color: "var(--hm-text-secondary)" }}>
          {currentUser.bio || "Add a summary about your engineering interests and hackathon goals."}
        </p>
        {(currentUser.certifications || currentUser.achievements || currentUser.hackathon_participation) && (
          <>
            <hr className="hm-divider" />
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "12px" }}>
              {currentUser.certifications && (
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "6px", fontWeight: 600, marginBottom: "4px" }}>
                    <Award size={16} strokeWidth={1.75} /> Certifications
                  </div>
                  <p className="hm-text-secondary" style={{ margin: 0 }}>{currentUser.certifications}</p>
                </div>
              )}
              {currentUser.achievements && (
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "6px", fontWeight: 600, marginBottom: "4px" }}>
                    <Trophy size={16} strokeWidth={1.75} /> Achievements
                  </div>
                  <p className="hm-text-secondary" style={{ margin: 0 }}>{currentUser.achievements}</p>
                </div>
              )}
              {currentUser.hackathon_participation && (
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "6px", fontWeight: 600, marginBottom: "4px" }}>
                    <Code2 size={16} strokeWidth={1.75} /> Hackathon Participation
                  </div>
                  <p className="hm-text-secondary" style={{ margin: 0 }}>{currentUser.hackathon_participation}</p>
                </div>
              )}
            </div>
          </>
        )}
      </div>

      {!loading && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "16px" }}>
          {/* Skills Card */}
          <div className="hm-card">
            <h2 className="hm-section-title" style={{ marginBottom: "10px" }}>Skills ({skills.length})</h2>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "14px" }}>
              {skills.map((s) => (
                <span key={s.id} style={{ display: "inline-flex", alignItems: "center", gap: "4px" }}>
                  <SkillBadge name={`${s.name} • ${s.proficiency}`} category={s.category} />
                  <button
                    type="button"
                    onClick={() => handleDeleteSkill(s.id)}
                    aria-label={`Remove ${s.name}`}
                    style={{ background: "none", border: "none", color: "var(--hm-text-muted)", cursor: "pointer", padding: 0 }}
                  >
                    <Trash2 size={13} strokeWidth={1.75} />
                  </button>
                </span>
              ))}
            </div>
            <form onSubmit={handleAddSkill} style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
              <input type="text" placeholder="Add skill" value={newSkill.name} onChange={(e) => setNewSkill({ ...newSkill, name: e.target.value })} className="hm-input" style={{ flex: 2 }} />
              <select value={newSkill.category} onChange={(e) => setNewSkill({ ...newSkill, category: e.target.value })} className="hm-input" style={{ flex: 1 }}>
                <option value="technical">Tech</option>
                <option value="non_technical">Non-Tech</option>
              </select>
              <select value={newSkill.proficiency} onChange={(e) => setNewSkill({ ...newSkill, proficiency: e.target.value })} className="hm-input" style={{ flex: 1 }}>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
              <button type="submit" className="hm-btn-outline-blue">
                <Plus size={15} strokeWidth={2} /> Add
              </button>
            </form>
          </div>

          {/* Learning Interests Card */}
          <div className="hm-card">
            <h2 className="hm-section-title" style={{ display: "flex", alignItems: "center", gap: "6px", marginBottom: "10px" }}>
              <BookOpen size={18} strokeWidth={1.75} /> Learning Interests ({interests.length})
            </h2>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "14px" }}>
              {interests.map((i) => (
                <span key={i.id} style={{ display: "inline-flex", alignItems: "center", gap: "4px" }}>
                  <SkillBadge name={`${i.topic} (${i.status})`} />
                  <button
                    type="button"
                    onClick={() => handleDeleteInterest(i.id)}
                    aria-label={`Remove ${i.topic}`}
                    style={{ background: "none", border: "none", color: "var(--hm-text-muted)", cursor: "pointer", padding: 0 }}
                  >
                    <Trash2 size={13} strokeWidth={1.75} />
                  </button>
                </span>
              ))}
            </div>
            <form onSubmit={handleAddInterest} style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
              <input type="text" placeholder="Topic" value={newInterest.topic} onChange={(e) => setNewInterest({ ...newInterest, topic: e.target.value })} className="hm-input" style={{ flex: 2 }} />
              <select value={newInterest.status} onChange={(e) => setNewInterest({ ...newInterest, status: e.target.value })} className="hm-input" style={{ flex: 1 }}>
                <option value="interested">Interested</option>
                <option value="learning">Learning</option>
                <option value="comfortable">Comfortable</option>
              </select>
              <button type="submit" className="hm-btn-outline-blue">
                <Plus size={15} strokeWidth={2} /> Add
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Projects Card */}
      <div className="hm-card">
        <h2 className="hm-section-title" style={{ display: "flex", alignItems: "center", gap: "6px", marginBottom: "12px" }}>
          <FolderGit2 size={18} strokeWidth={1.75} /> Projects ({projects.length})
        </h2>
        <div style={{ display: "flex", flexDirection: "column", gap: "10px", marginBottom: "14px" }}>
          {projects.map((p) => (
            <div key={p.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", paddingBottom: "10px", borderBottom: "1px solid var(--hm-divider)" }}>
              <div>
                <div style={{ fontWeight: 600 }}>{p.title}</div>
                <p style={{ margin: "2px 0 4px", fontSize: "13px", color: "var(--hm-text-secondary)" }}>{p.description}</p>
                <span className="hm-badge">{p.technologies}</span>
              </div>
              <button type="button" onClick={() => handleDeleteProject(p.id)} className="hm-btn-ghost">
                <Trash2 size={15} strokeWidth={1.75} />
              </button>
            </div>
          ))}
        </div>
        <form onSubmit={handleAddProject} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "8px" }}>
          <input type="text" required placeholder="Project title" value={newProject.title} onChange={(e) => setNewProject({ ...newProject, title: e.target.value })} className="hm-input" />
          <input type="text" required placeholder="Technologies (e.g. React, FastAPI)" value={newProject.technologies} onChange={(e) => setNewProject({ ...newProject, technologies: e.target.value })} className="hm-input" />
          <input type="text" required placeholder="Short description" value={newProject.description} onChange={(e) => setNewProject({ ...newProject, description: e.target.value })} className="hm-input" />
          <button type="submit" className="hm-btn-primary">Add Project</button>
        </form>
      </div>
    </div>
  );
}
