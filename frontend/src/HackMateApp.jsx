import React, { Suspense, lazy, useCallback, useEffect, useMemo, useState } from "react";
import {
  Bookmark,
  BriefcaseBusiness,
  Calendar,
  Check,
  ExternalLink,
  Lightbulb,
  MessageCircle,
  Plus,
  RefreshCw,
  Search,
  Send,
  Trash2,
  UserPlus,
  Users,
  X,
} from "lucide-react";
import { API_BASE, apiRequest } from "./api";
import CommunityPanel from "./components/CommunityPanel";
import MainNavigation from "./components/ui/MainNavigation";
import ModalDialog from "./components/ui/ModalDialog";
import ToastRegion from "./components/ui/ToastRegion";
import {
  Avatar,
  CompatibilityScore,
  ConfirmationDialog,
  EmptyState,
  LoadingSkeleton,
  SkillBadge,
  VerificationBadge,
} from "./components/ui/SharedUI";

const AdminPanel = lazy(() => import("./components/AdminPanel"));
const NotificationsPanel = lazy(() => import("./components/NotificationsPanel"));
const ProfilePanel = lazy(() => import("./components/ProfilePanel"));

const VALID_TABS = new Set([
  "home",
  "teammates",
  "hackathons",
  "workspace",
  "community",
  "notifications",
  "profile",
  "admin",
]);

function getInitialTab() {
  const hash = window.location.hash.replace("#", "").trim();
  return VALID_TABS.has(hash) ? hash : "home";
}

const PILLARS = {
  frontend: {
    title: "Frontend Engineering",
    keywords: [
      "react", "vue", "angular", "next", "tailwind", "css", "html",
      "javascript", "typescript", "svelte", "web", "ui",
    ],
    color: "#0A66C2",
  },
  backend: {
    title: "Backend & Cloud",
    keywords: [
      "python", "fastapi", "django", "node", "express", "sql", "postgres",
      "mongodb", "docker", "aws", "kubernetes", "go", "java", "devops", "redis",
    ],
    color: "#004182",
  },
  ai: {
    title: "AI & Machine Learning",
    keywords: [
      "machine learning", "ml", "ai", "deep learning", "pytorch", "tensorflow",
      "llm", "langchain", "nlp", "computer vision", "pandas", "data science",
    ],
    color: "#057642",
  },
  design: {
    title: "Pitch & UI/UX Design",
    keywords: [
      "figma", "ui", "ux", "design", "prototyping", "product",
      "pitching", "presentation", "research", "branding",
    ],
    color: "#B24020",
  },
};

function getExactHackathonUrl(h) {
  if (!h) return "#";
  const url = (h.application_url || h.source_url || "").trim();
  if (url) return url.startsWith("http") ? url : `https://${url}`;
  return "#";
}

function getDeadlineCountdown(deadline) {
  if (!deadline) return "Deadline TBA";
  const diffMs = new Date(deadline).getTime() - Date.now();
  if (Number.isNaN(diffMs)) return "Deadline TBA";
  if (diffMs <= 0) return "Closed";
  const days = Math.floor(diffMs / (1000 * 60 * 60 * 24));
  const hours = Math.floor((diffMs % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
  return days > 0 ? `${days}d ${hours}h left` : `${hours}h left`;
}

async function fetchAuthenticatedUser(jwt) {
  const me = await apiRequest("/api/v1/auth/me", { token: jwt });
  let profile = null;
  try {
    profile = await apiRequest(`/api/v1/profiles/${me.id}`, { token: jwt });
  } catch (err) {
    if (!err.message.toLowerCase().includes("not found")) {
      throw err;
    }
  }
  const skills = await apiRequest("/api/v1/skills", { token: jwt }).catch(() => []);
  return {
    id: me.id,
    email: me.email,
    is_admin: Boolean(me.is_admin),
    is_active: Boolean(me.is_active),
    full_name: profile?.full_name || me.email.split("@")[0],
    headline: profile?.headline || "",
    avatar_url: profile?.avatar_url || "",
    cover_image_url: profile?.cover_image_url || "",
    college: profile?.college || "",
    department: profile?.department || "",
    year_of_study: profile?.year_of_study || 1,
    bio: profile?.bio || "",
    certifications: profile?.certifications || "",
    achievements: profile?.achievements || "",
    hackathon_participation: profile?.hackathon_participation || "",
    github_url: profile?.github_url || "",
    linkedin_url: profile?.linkedin_url || "",
    college_email_verified: Boolean(profile?.college_email_verified),
    github_verified: Boolean(profile?.github_verified),
    github_username: profile?.github_username || "",
    linkedin_linked: Boolean(profile?.linkedin_linked),
    identity_review_status: profile?.identity_review_status || "unsubmitted",
    skills: (skills || []).map((s) => s.name),
    profileComplete: Boolean(profile),
  };
}

export default function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem("hm_theme") || "light");
  useEffect(() => {
    localStorage.setItem("hm_theme", theme);
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  const [token, setToken] = useState(() => localStorage.getItem("hm_token") || "");
  const [currentUser, setCurrentUser] = useState(null);
  const [sessionLoading, setSessionLoading] = useState(() =>
    Boolean(localStorage.getItem("hm_token"))
  );

  const [tab, setTabState] = useState(getInitialTab);
  const [globalSearch, setGlobalSearch] = useState("");
  const [statusNotice, setStatusNotice] = useState({ type: "", text: "" });
  const [pendingActions, setPendingActions] = useState({});
  const [confirmState, setConfirmState] = useState({
    open: false,
    title: "",
    message: "",
    confirmLabel: "Confirm",
    onConfirm: null,
  });

  const setTab = useCallback((nextTab) => {
    const safeTab = VALID_TABS.has(nextTab) ? nextTab : "home";
    setTabState(safeTab);
    if (window.location.hash !== `#${safeTab}`) {
      window.history.pushState(null, "", `#${safeTab}`);
    }
    window.scrollTo({ top: 0, behavior: "auto" });
  }, []);

  useEffect(() => {
    const handleHashChange = () => {
      const next = window.location.hash.replace("#", "").trim();
      if (VALID_TABS.has(next)) setTabState(next);
    };
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  useEffect(() => {
    if (!statusNotice.text) return undefined;
    const timer = window.setTimeout(() => {
      setStatusNotice({ type: "", text: "" });
    }, 5000);
    return () => window.clearTimeout(timer);
  }, [statusNotice]);

  // Auth states
  const [authMode, setAuthMode] = useState("login");
  const [authError, setAuthError] = useState("");
  const [authSubmitting, setAuthSubmitting] = useState(false);
  const [loginForm, setLoginForm] = useState({ email: "", password: "" });
  const [registerForm, setRegisterForm] = useState({
    email: "",
    password: "",
    full_name: "",
    college: "",
    department: "Computer Science",
    year_of_study: 2,
    skills: "React, FastAPI, Docker, PyTorch",
  });

  // Forgot / Reset Password Modal
  const [showForgotModal, setShowForgotModal] = useState(false);
  const [forgotEmail, setForgotEmail] = useState("");
  const [forgotStep, setForgotStep] = useState("request");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [forgotMsg, setForgotMsg] = useState("");
  const [forgotError, setForgotError] = useState("");
  const [forgotLoading, setForgotLoading] = useState(false);

  // Hackathons & Discovery
  const [hackathons, setHackathons] = useState([]);
  const [savedHackathons, setSavedHackathons] = useState([]);
  const [recommendedHackathons, setRecommendedHackathons] = useState([]);
  const [showSavedOnly, setShowSavedOnly] = useState(false);
  const [hackFilters, setHackFilters] = useState({
    search: "",
    platform: "",
    mode: "",
    domain: "",
    is_free: "",
    upcoming_only: false,
    sort_by: "deadline",
  });
  const [selectedHackathon, setSelectedHackathon] = useState(null);

  // Intelligent Matching & Teammates
  const [recommendations, setRecommendations] = useState([]);
  const [teamMissingDomains, setTeamMissingDomains] = useState([]);
  const [matchLoading, setMatchLoading] = useState(false);
  const [matchFilters, setMatchFilters] = useState({
    team_id: "",
    domain: "",
    department: "",
    skill: "",
  });

  // Teams, Chat, Ideas, Invitations, Notifications
  const [myTeams, setMyTeams] = useState([]);
  const [allTeams, setAllTeams] = useState([]);
  const [activeTeamId, setActiveTeamId] = useState(null);
  const [teamMessages, setTeamMessages] = useState([]);
  const [teamIdeas, setTeamIdeas] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [newIdea, setNewIdea] = useState({ title: "", description: "", tech_stack: "" });
  const [receivedInvites, setReceivedInvites] = useState([]);
  const [sentInvites, setSentInvites] = useState([]);
  const [unreadNotifications, setUnreadNotifications] = useState(0);

  // Modals
  const [formingHackathon, setFormingHackathon] = useState(null);
  const [inspectedStudent, setInspectedStudent] = useState(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const resetTok = params.get("reset_token");
    if (resetTok) {
      setResetToken(resetTok);
      setForgotStep("reset");
      setShowForgotModal(true);
    }

    const ghCode = params.get("code");
    const ghState = params.get("state");
    const emailTok = params.get("verify_email_token");
    const activeJwt = localStorage.getItem("hm_token");

    if (activeJwt && ghCode && ghState) {
      apiRequest("/api/v1/verification/github/callback", {
        method: "POST",
        token: activeJwt,
        body: { code: ghCode, state: ghState },
      })
        .then(async (res) => {
          const updated = await fetchAuthenticatedUser(activeJwt);
          setCurrentUser(updated);
          setStatusNotice({ type: "success", text: res.detail || "GitHub verified." });
          window.history.replaceState({}, document.title, window.location.pathname);
        })
        .catch((err) => {
          setStatusNotice({ type: "error", text: err.message });
        });
    } else if (activeJwt && emailTok) {
      apiRequest("/api/v1/verification/email/confirm", {
        method: "POST",
        token: activeJwt,
        body: { token: emailTok },
      })
        .then(async (res) => {
          const updated = await fetchAuthenticatedUser(activeJwt);
          setCurrentUser(updated);
          setStatusNotice({ type: "success", text: res.detail || "College email verified." });
          window.history.replaceState({}, document.title, window.location.pathname);
        })
        .catch((err) => {
          setStatusNotice({ type: "error", text: err.message });
        });
    }
  }, []);

  const loadWorkspaceData = async (jwt) => {
    const [mineRes, allRes, recRes, sentRes, notifRes] = await Promise.all([
      apiRequest("/api/v1/teams?mine=true&limit=50", { token: jwt }).catch(() => ({ items: [] })),
      apiRequest("/api/v1/teams?limit=50", { token: jwt }).catch(() => ({ items: [] })),
      apiRequest("/api/v1/invitations/received", { token: jwt }).catch(() => []),
      apiRequest("/api/v1/invitations/sent", { token: jwt }).catch(() => []),
      apiRequest("/api/v1/notifications/unread-count", { token: jwt }).catch(() => ({ unread_count: 0 })),
    ]);
    const mine = mineRes.items || [];
    setMyTeams(mine);
    setAllTeams(allRes.items || []);
    setReceivedInvites(recRes || []);
    setSentInvites(sentRes || []);
    setUnreadNotifications(notifRes.unread_count || 0);
    if (mine.length > 0 && (!activeTeamId || !mine.some((t) => t.id === activeTeamId))) {
      setActiveTeamId(mine[0].id);
    } else if (mine.length === 0) {
      setActiveTeamId(null);
    }
  };

  const loadHackathons = async (activeJwt = token) => {
    const params = new URLSearchParams({ limit: "50", sort_by: hackFilters.sort_by });
    if (hackFilters.search.trim()) params.set("search", hackFilters.search.trim());
    if (hackFilters.platform) params.set("platform", hackFilters.platform);
    if (hackFilters.mode) params.set("mode", hackFilters.mode);
    if (hackFilters.domain.trim()) params.set("domain", hackFilters.domain.trim());
    if (hackFilters.is_free !== "") params.set("is_free", hackFilters.is_free);
    if (hackFilters.upcoming_only) params.set("upcoming_only", "true");

    const hData = await apiRequest(`/api/v1/hackathons?${params.toString()}`).catch(() => null);
    if (hData) {
      const list = hData.items || [];
      setHackathons(list);
      if (!selectedHackathon && list.length > 0) {
        setSelectedHackathon(list[0]);
      }
    }

    if (activeJwt) {
      const [saved, rec] = await Promise.all([
        apiRequest("/api/v1/hackathons/saved", { token: activeJwt }).catch(() => []),
        apiRequest("/api/v1/hackathons/recommended?limit=4", { token: activeJwt }).catch(() => []),
      ]);
      setSavedHackathons(saved || []);
      setRecommendedHackathons(rec || []);
    }
  };

  const loadRecommendations = async (activeJwt = token) => {
    if (!activeJwt) return;
    setMatchLoading(true);
    try {
      const params = new URLSearchParams({ limit: "24" });
      if (matchFilters.team_id) params.set("team_id", matchFilters.team_id);
      if (matchFilters.domain) params.set("domain", matchFilters.domain);
      if (matchFilters.department.trim()) params.set("department", matchFilters.department.trim());
      if (matchFilters.skill.trim()) params.set("skill", matchFilters.skill.trim());
      const res = await apiRequest(`/api/v1/matching/recommendations?${params.toString()}`, {
        token: activeJwt,
      });
      setRecommendations(res.items || []);
      setTeamMissingDomains(res.team_missing_domains || []);
    } catch {
      setRecommendations([]);
    } finally {
      setMatchLoading(false);
    }
  };

  const loadData = async (activeJwt = token) => {
    await fetch(`${API_BASE}/health`).catch(() => null);
    await loadHackathons(activeJwt);
    if (activeJwt) {
      await Promise.all([loadWorkspaceData(activeJwt), loadRecommendations(activeJwt)]);
    }
  };

  useEffect(() => {
    async function restoreSession() {
      if (!token) {
        setSessionLoading(false);
        await loadData("");
        return;
      }
      try {
        const user = await fetchAuthenticatedUser(token);
        setCurrentUser(user);
        await loadData(token);
      } catch {
        localStorage.removeItem("hm_token");
        setToken("");
        setCurrentUser(null);
      } finally {
        setSessionLoading(false);
      }
    }
    void restoreSession();
  }, []);

  useEffect(() => {
    if (!currentUser) return undefined;
    const timer = window.setTimeout(() => {
      void loadHackathons(token);
    }, 220);
    return () => window.clearTimeout(timer);
  }, [hackFilters]);

  useEffect(() => {
    if (!currentUser || !token) return undefined;
    const timer = window.setTimeout(() => {
      void loadRecommendations(token);
    }, 220);
    return () => window.clearTimeout(timer);
  }, [matchFilters]);

  const activeTeam = useMemo(
    () => myTeams.find((t) => t.id === activeTeamId) || myTeams[0] || null,
    [myTeams, activeTeamId]
  );

  useEffect(() => {
    if (!token || !activeTeam) {
      setTeamMessages([]);
      setTeamIdeas([]);
      return;
    }
    let cancelled = false;
    async function loadTeamDetails() {
      const [msgs, ideas] = await Promise.all([
        apiRequest(`/api/v1/teams/${activeTeam.id}/messages`, { token }).catch(() => []),
        apiRequest(`/api/v1/teams/${activeTeam.id}/ideas`, { token }).catch(() => []),
      ]);
      if (!cancelled) {
        setTeamMessages(msgs || []);
        setTeamIdeas(ideas || []);
      }
    }
    void loadTeamDetails();
    return () => {
      cancelled = true;
    };
  }, [token, activeTeam?.id]);

  // Auth handlers
  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    setAuthSubmitting(true);
    try {
      const data = await apiRequest("/api/v1/auth/login", {
        method: "POST",
        body: { email: loginForm.email, password: loginForm.password },
      });
      const jwt = data.access_token;
      const user = await fetchAuthenticatedUser(jwt);
      localStorage.setItem("hm_token", jwt);
      setToken(jwt);
      setCurrentUser(user);
      await loadData(jwt);
    } catch (err) {
      setAuthError(err.message || "Sign in failed.");
    } finally {
      setAuthSubmitting(false);
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    setAuthSubmitting(true);
    try {
      await apiRequest("/api/v1/auth/register", {
        method: "POST",
        body: { email: registerForm.email, password: registerForm.password },
      });
      const loginData = await apiRequest("/api/v1/auth/login", {
        method: "POST",
        body: { email: registerForm.email, password: registerForm.password },
      });
      const jwt = loginData.access_token;

      await apiRequest("/api/v1/profiles", {
        method: "POST",
        token: jwt,
        body: {
          full_name: registerForm.full_name.trim(),
          college: registerForm.college.trim() || null,
          department: registerForm.department.trim() || null,
          year_of_study: Number(registerForm.year_of_study) || 1,
        },
      });

      const skillNames = registerForm.skills
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      for (const name of skillNames) {
        await apiRequest("/api/v1/skills", {
          method: "POST",
          token: jwt,
          body: { name: name.slice(0, 80), category: "technical", proficiency: "intermediate" },
        }).catch(() => null);
      }

      const user = await fetchAuthenticatedUser(jwt);
      localStorage.setItem("hm_token", jwt);
      setToken(jwt);
      setCurrentUser(user);
      await loadData(jwt);
    } catch (err) {
      setAuthError(err.message || "Registration failed.");
    } finally {
      setAuthSubmitting(false);
    }
  };

  const handleLogout = () => {
    setToken("");
    setCurrentUser(null);
    setMyTeams([]);
    setAllTeams([]);
    setReceivedInvites([]);
    setSentInvites([]);
    localStorage.removeItem("hm_token");
    setTab("home");
  };

  const handleForgotPasswordRequest = async (e) => {
    e.preventDefault();
    setForgotError("");
    setForgotLoading(true);
    try {
      const res = await apiRequest("/api/v1/auth/forgot-password", {
        method: "POST",
        body: { email: forgotEmail },
      });
      setForgotMsg(res.detail);
      setForgotStep("reset");
    } catch (err) {
      if (err.message && err.message.includes("SMTP_HOST")) {
        setForgotError(
          "Password reset email is not configured on this server yet. An administrator must configure SMTP settings (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM) in .env."
        );
      } else {
        setForgotError(err.message);
      }
    } finally {
      setForgotLoading(false);
    }
  };

  const handleResetPasswordConfirm = async (e) => {
    e.preventDefault();
    setForgotError("");
    setForgotLoading(true);
    try {
      await apiRequest("/api/v1/auth/reset-password/verify", {
        method: "POST",
        body: { token: resetToken.trim() },
      });
      const res = await apiRequest("/api/v1/auth/reset-password", {
        method: "POST",
        body: { token: resetToken.trim(), new_password: newPassword },
      });
      setForgotMsg(res.detail);
      setForgotStep("done");
    } catch (err) {
      setForgotError(err.message);
    } finally {
      setForgotLoading(false);
    }
  };

  const handleCreateSquad = async (hackathon, squadName, problemStatement, maxSize) => {
    try {
      const created = await apiRequest("/api/v1/teams", {
        method: "POST",
        token,
        body: {
          name: squadName.trim(),
          description: problemStatement.trim() || null,
          hackathon_id: hackathon.id,
          max_size: Number(maxSize) || 4,
        },
      });
      await loadWorkspaceData(token);
      setActiveTeamId(created.id);
      setFormingHackathon(null);
      setTab("workspace");
      setStatusNotice({ type: "success", text: `Team "${created.name}" created.` });
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    }
  };

  const handleJoinTeam = async (teamId) => {
    const key = `join:${teamId}`;
    if (pendingActions[key]) return;
    setPendingActions((prev) => ({ ...prev, [key]: true }));
    try {
      const joined = await apiRequest(`/api/v1/teams/${teamId}/join`, { method: "POST", token });
      await loadWorkspaceData(token);
      setActiveTeamId(joined.id);
      setStatusNotice({ type: "success", text: `Joined "${joined.name}".` });
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    } finally {
      setPendingActions((prev) => ({ ...prev, [key]: false }));
    }
  };

  const handleLeaveTeam = async (teamId) => {
    try {
      const res = await apiRequest(`/api/v1/teams/${teamId}/leave`, { method: "POST", token });
      await loadWorkspaceData(token);
      setStatusNotice({ type: "success", text: res.detail });
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    }
  };

  const handleDeleteTeam = (team) => {
    setConfirmState({
      open: true,
      title: `Delete "${team.name}"?`,
      message: "This will permanently delete the team, its chat history, and project ideas.",
      confirmLabel: "Delete Team",
      onConfirm: async () => {
        try {
          await apiRequest(`/api/v1/teams/${team.id}`, { method: "DELETE", token });
          await loadWorkspaceData(token);
          setStatusNotice({ type: "success", text: "Team deleted." });
        } catch (err) {
          setStatusNotice({ type: "error", text: err.message });
        } finally {
          setConfirmState((prev) => ({ ...prev, open: false }));
        }
      },
    });
  };

  const handleToggleSaveHackathon = async (hackId) => {
    const key = `save:${hackId}`;
    if (pendingActions[key]) return;
    setPendingActions((prev) => ({ ...prev, [key]: true }));
    const isSaved = savedHackathons.some((h) => h.id === hackId);
    try {
      if (isSaved) {
        await apiRequest(`/api/v1/hackathons/${hackId}/save`, { method: "DELETE", token });
        setSavedHackathons(savedHackathons.filter((h) => h.id !== hackId));
        setStatusNotice({ type: "success", text: "Removed from saved hackathons." });
      } else {
        await apiRequest(`/api/v1/hackathons/${hackId}/save`, { method: "POST", token });
        await loadHackathons(token);
        setStatusNotice({ type: "success", text: "Hackathon saved." });
      }
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    } finally {
      setPendingActions((prev) => ({ ...prev, [key]: false }));
    }
  };

  const skillMatrix = useMemo(() => {
    if (!activeTeam || !activeTeam.members) {
      return { frontend: 0, backend: 0, ai: 0, design: 0, missing: ["Frontend", "Backend", "AI/ML", "Design"] };
    }
    const allSkills = activeTeam.members
      .flatMap((m) => (Array.isArray(m.skills) ? m.skills : []))
      .map((s) => s.toLowerCase().trim());

    const coverage = { frontend: 0, backend: 0, ai: 0, design: 0 };
    Object.keys(PILLARS).forEach((p) => {
      const hits = allSkills.filter((s) =>
        PILLARS[p].keywords.some((kw) => s.includes(kw))
      ).length;
      coverage[p] = Math.min(100, hits * 35);
    });

    const missing = [];
    if (coverage.frontend < 30) missing.push("Frontend");
    if (coverage.backend < 30) missing.push("Backend");
    if (coverage.ai < 30) missing.push("AI / ML");
    if (coverage.design < 30) missing.push("Design");

    return { ...coverage, missing };
  }, [activeTeam]);

  const handleSendInvite = async (student) => {
    const targetTeamId = matchFilters.team_id || activeTeam?.id;
    if (!targetTeamId) {
      setStatusNotice({ type: "error", text: "Create or join a team first before inviting teammates." });
      setTab("hackathons");
      return;
    }
    const uid = student.user_id || student.id;
    const key = `invite:${uid}`;
    if (pendingActions[key]) return;
    setPendingActions((prev) => ({ ...prev, [key]: true }));
    try {
      await apiRequest("/api/v1/invitations", {
        method: "POST",
        token,
        body: {
          team_id: targetTeamId,
          invitee_id: uid,
          message: "Join our hackathon team!",
        },
      });
      await Promise.all([loadWorkspaceData(token), loadRecommendations(token)]);
      setStatusNotice({ type: "success", text: `Invitation sent to ${student.full_name}.` });
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    } finally {
      setPendingActions((prev) => ({ ...prev, [key]: false }));
    }
  };

  const handleInviteDecision = async (invId, action) => {
    try {
      await apiRequest(`/api/v1/invitations/${invId}/${action}`, { method: "POST", token });
      await loadWorkspaceData(token);
      setStatusNotice({ type: "success", text: `Invitation ${action}ed.` });
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    }
  };

  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || !activeTeam) return;
    try {
      const created = await apiRequest(`/api/v1/teams/${activeTeam.id}/messages`, {
        method: "POST",
        token,
        body: { content: chatInput.trim() },
      });
      setTeamMessages([...teamMessages, created]);
      setChatInput("");
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    }
  };

  const handleCreateIdea = async (e) => {
    e.preventDefault();
    if (!activeTeam) return;
    try {
      const created = await apiRequest(`/api/v1/teams/${activeTeam.id}/ideas`, {
        method: "POST",
        token,
        body: {
          title: newIdea.title.trim(),
          description: newIdea.description.trim(),
          tech_stack: newIdea.tech_stack.trim() || null,
        },
      });
      setTeamIdeas([created, ...teamIdeas]);
      setNewIdea({ title: "", description: "", tech_stack: "" });
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    }
  };

  const handleToggleIdeaStatus = async (idea) => {
    const nextStatus = idea.status === "selected" ? "proposed" : "selected";
    try {
      const updated = await apiRequest(`/api/v1/teams/${activeTeam.id}/ideas/${idea.id}`, {
        method: "PATCH",
        token,
        body: { status: nextStatus },
      });
      setTeamIdeas(teamIdeas.map((item) => (item.id === idea.id ? updated : item)));
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    }
  };

  const handleDeleteIdea = async (ideaId) => {
    try {
      await apiRequest(`/api/v1/teams/${activeTeam.id}/ideas/${ideaId}`, { method: "DELETE", token });
      setTeamIdeas(teamIdeas.filter((item) => item.id !== ideaId));
    } catch (err) {
      setStatusNotice({ type: "error", text: err.message });
    }
  };

  const handleGlobalSearchSubmit = () => {
    if (!globalSearch.trim()) return;
    setHackFilters((prev) => ({ ...prev, search: globalSearch.trim() }));
    setMatchFilters((prev) => ({ ...prev, skill: globalSearch.trim() }));
    setTab("teammates");
  };

  const profileCompletionPct = useMemo(() => {
    if (!currentUser) return 0;
    let score = 20;
    if (currentUser.headline) score += 15;
    if (currentUser.college) score += 15;
    if (currentUser.bio) score += 15;
    if (currentUser.skills?.length > 0) score += 20;
    if (currentUser.github_url || currentUser.linkedin_url) score += 15;
    return Math.min(100, score);
  }, [currentUser]);

  const pendingReceived = receivedInvites.filter((i) => i.status === "pending");
  const pendingSent = sentInvites.filter((i) => i.status === "pending");
  const openTeamsToJoin = allTeams.filter(
    (t) => !t.members.some((m) => m.user_id === currentUser?.id)
  );
  const displayedHackathons = showSavedOnly ? savedHackathons : hackathons;

  if (sessionLoading) {
    return (
      <div className="hm-shell" style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
        <p style={{ color: "var(--hm-primary)", fontWeight: 600 }}>Loading HackMate...</p>
      </div>
    );
  }

  // ==========================================
  // UN-AUTHENTICATED VIEW (LINKEDIN-INSPIRED)
  // ==========================================
  if (!currentUser) {
    return (
      <div style={{ minHeight: "100vh", backgroundColor: "var(--hm-bg)", color: "var(--hm-text)" }}>
        <header style={{ backgroundColor: "var(--hm-card)", borderBottom: "1px solid var(--hm-border)", padding: "12px 24px" }}>
          <div style={{ maxWidth: "1128px", margin: "0 auto", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <svg width="32" height="32" viewBox="0 0 48 48" fill="none">
                <rect width="48" height="48" rx="8" fill="var(--hm-primary)" />
                <path d="M15 14V34M33 14V34M15 24H33" stroke="#FFFFFF" strokeWidth="4.5" strokeLinecap="round" />
              </svg>
              <span style={{ fontSize: "20px", fontWeight: 700, color: "var(--hm-primary)" }}>
                HackMate
              </span>
            </div>
            <div style={{ display: "flex", gap: "8px" }}>
              <button type="button" className="hm-btn-ghost" onClick={() => setAuthMode("register")}>
                Join now
              </button>
              <button type="button" className="hm-btn-outline-blue" onClick={() => setAuthMode("login")}>
                Sign in
              </button>
            </div>
          </div>
        </header>

        <main style={{ maxWidth: "1128px", margin: "0 auto", padding: "40px 16px", display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: "40px", alignItems: "center" }}>
          <div>
            <h1 style={{ fontSize: "36px", fontWeight: 600, lineHeight: 1.2, color: "var(--hm-primary-dark)", margin: "0 0 16px" }}>
              Welcome to your student hackathon network
            </h1>
            <p style={{ fontSize: "16px", color: "var(--hm-text-secondary)", lineHeight: 1.5, marginBottom: "24px" }}>
              Connect with verified student engineers and designers, form balanced hackathon teams, and discover upcoming competitions.
            </p>
            <div className="hm-card" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <Users size={18} strokeWidth={1.75} style={{ color: "var(--hm-primary)" }} />
                <span>Explainable complementary teammate matching</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <BriefcaseBusiness size={18} strokeWidth={1.75} style={{ color: "var(--hm-primary)" }} />
                <span>Live hackathon discovery with deadline tracking</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <MessageCircle size={18} strokeWidth={1.75} style={{ color: "var(--hm-primary)" }} />
                <span>Persistent team chat, project ideas, and community</span>
              </div>
            </div>
          </div>

          <div className="hm-card" style={{ padding: "24px" }}>
            <h2 style={{ fontSize: "22px", fontWeight: 600, margin: "0 0 4px" }}>
              {authMode === "login" ? "Sign in" : "Create your HackMate profile"}
            </h2>
            <p className="hm-text-secondary" style={{ margin: "0 0 16px" }}>
              {authMode === "login"
                ? "Stay updated on your hackathon teams and network"
                : "Make the most of your student builder journey"}
            </p>

            {authError && (
              <div style={{ padding: "10px", border: "1px solid var(--hm-danger)", borderRadius: "4px", color: "var(--hm-danger)", fontSize: "13px", marginBottom: "12px" }}>
                {authError}
              </div>
            )}

            {authMode === "register" ? (
              <form onSubmit={handleRegisterSubmit}>
                <label className="hm-label">Full name</label>
                <input type="text" required placeholder="Ada Lovelace" value={registerForm.full_name} onChange={(e) => setRegisterForm({ ...registerForm, full_name: e.target.value })} className="hm-input" />
                <label className="hm-label">Email</label>
                <input type="email" required placeholder="name@college.edu" value={registerForm.email} onChange={(e) => setRegisterForm({ ...registerForm, email: e.target.value })} className="hm-input" />
                <label className="hm-label">Password (12+ characters)</label>
                <input type="password" required minLength={12} value={registerForm.password} onChange={(e) => setRegisterForm({ ...registerForm, password: e.target.value })} className="hm-input" />
                <div style={{ display: "flex", gap: "10px" }}>
                  <div style={{ flex: 2 }}>
                    <label className="hm-label">College / University</label>
                    <input type="text" required value={registerForm.college} onChange={(e) => setRegisterForm({ ...registerForm, college: e.target.value })} className="hm-input" />
                  </div>
                  <div style={{ flex: 1 }}>
                    <label className="hm-label">Year</label>
                    <select value={registerForm.year_of_study} onChange={(e) => setRegisterForm({ ...registerForm, year_of_study: e.target.value })} className="hm-input">
                      <option value={1}>1st</option>
                      <option value={2}>2nd</option>
                      <option value={3}>3rd</option>
                      <option value={4}>4th</option>
                    </select>
                  </div>
                </div>
                <label className="hm-label">Skills (comma-separated)</label>
                <input type="text" value={registerForm.skills} onChange={(e) => setRegisterForm({ ...registerForm, skills: e.target.value })} className="hm-input" />
                <button type="submit" disabled={authSubmitting} className="hm-btn-primary" style={{ width: "100%", marginTop: "16px", padding: "10px" }}>
                  {authSubmitting ? "Creating account..." : "Agree & Join"}
                </button>
              </form>
            ) : (
              <form onSubmit={handleLoginSubmit}>
                <label className="hm-label">Email</label>
                <input type="email" required placeholder="student@college.edu" value={loginForm.email} onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })} className="hm-input" />
                <label className="hm-label">Password</label>
                <input type="password" required placeholder="••••••••••••" value={loginForm.password} onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })} className="hm-input" />
                <div style={{ marginTop: "8px" }}>
                  <button
                    type="button"
                    onClick={() => {
                      setForgotEmail(loginForm.email || "");
                      setForgotStep("request");
                      setForgotMsg("");
                      setForgotError("");
                      setShowForgotModal(true);
                    }}
                    style={{ background: "none", border: "none", color: "var(--hm-primary)", fontSize: "13px", fontWeight: 600, cursor: "pointer", padding: 0 }}
                  >
                    Forgot password?
                  </button>
                </div>
                <button type="submit" disabled={authSubmitting} className="hm-btn-primary" style={{ width: "100%", marginTop: "16px", padding: "10px" }}>
                  {authSubmitting ? "Signing in..." : "Sign in"}
                </button>
              </form>
            )}

            <hr className="hm-divider" style={{ margin: "16px 0" }} />
            <div style={{ textAlign: "center", fontSize: "13px" }}>
              {authMode === "login" ? (
                <>
                  New to HackMate?{" "}
                  <button type="button" onClick={() => setAuthMode("register")} style={{ background: "none", border: "none", color: "var(--hm-primary)", fontWeight: 600, cursor: "pointer" }}>
                    Join now
                  </button>
                </>
              ) : (
                <>
                  Already on HackMate?{" "}
                  <button type="button" onClick={() => setAuthMode("login")} style={{ background: "none", border: "none", color: "var(--hm-primary)", fontWeight: 600, cursor: "pointer" }}>
                    Sign in
                  </button>
                </>
              )}
            </div>
          </div>
        </main>

        <ModalDialog
          open={showForgotModal}
          title="Reset Password"
          onClose={() => setShowForgotModal(false)}
          maxWidth="440px"
        >
          {forgotError && (
            <div style={{ color: "var(--hm-danger)", fontSize: "13px", marginBottom: "10px" }}>
              {forgotError}
            </div>
          )}
          {forgotStep === "request" && (
            <form onSubmit={handleForgotPasswordRequest}>
              <p className="hm-text-secondary" style={{ marginBottom: "12px" }}>
                Enter your registered email to receive a password reset link and token.
              </p>
              <input
                type="email"
                required
                placeholder="student@college.edu"
                value={forgotEmail}
                onChange={(e) => setForgotEmail(e.target.value)}
                className="hm-input"
              />
              <div style={{ display: "flex", gap: "8px", marginTop: "14px" }}>
                <button type="submit" disabled={forgotLoading} className="hm-btn-primary" style={{ flex: 1 }}>
                  {forgotLoading ? "Sending..." : "Send reset email"}
                </button>
                <button type="button" className="hm-btn-secondary" onClick={() => setForgotStep("reset")}>
                  Have token
                </button>
              </div>
            </form>
          )}
          {forgotStep === "reset" && (
            <form onSubmit={handleResetPasswordConfirm}>
              {forgotMsg && (
                <div style={{ color: "var(--hm-success)", fontSize: "13px", marginBottom: "10px" }}>
                  {forgotMsg}
                </div>
              )}
              <label className="hm-label">Reset Token</label>
              <input
                type="text"
                required
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                className="hm-input"
              />
              <label className="hm-label">New Password (12+ chars)</label>
              <input
                type="password"
                required
                minLength={12}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="hm-input"
              />
              <button type="submit" disabled={forgotLoading} className="hm-btn-primary" style={{ width: "100%", marginTop: "14px" }}>
                {forgotLoading ? "Resetting..." : "Set new password"}
              </button>
            </form>
          )}
          {forgotStep === "done" && (
            <div>
              <div style={{ color: "var(--hm-success)", marginBottom: "14px" }}>{forgotMsg}</div>
              <button
                type="button"
                className="hm-btn-primary"
                style={{ width: "100%" }}
                onClick={() => setShowForgotModal(false)}
              >
                Return to Sign in
              </button>
            </div>
          )}
        </ModalDialog>
      </div>
    );
  }

  // ==========================================
  // AUTHENTICATED APPLICATION (LINKEDIN SHELL)
  // ==========================================
  return (
    <div className="hm-shell">
      <MainNavigation
        activeTab={tab}
        onSelectTab={setTab}
        currentUser={currentUser}
        theme={theme}
        onToggleTheme={() => setTheme(theme === "dark" ? "light" : "dark")}
        unreadNotifications={unreadNotifications}
        pendingInvites={pendingReceived.length}
        globalSearch={globalSearch}
        onGlobalSearchChange={setGlobalSearch}
        onGlobalSearchSubmit={handleGlobalSearchSubmit}
        onLogout={handleLogout}
      />

      <main id="main-content" tabIndex={-1} className="hm-container" style={{ outline: "none" }}>

        {/* HOME — 3-COLUMN LINKEDIN FEED */}
        {tab === "home" && (
          <div className="hm-three-col">
            {/* Left Column: Profile Summary */}
            <aside className="hm-card-flush">
              <div style={{ height: "56px", backgroundColor: "var(--hm-primary-dark)" }} />
              <div style={{ padding: "0 14px 14px", textAlign: "center" }}>
                <div style={{ marginTop: "-32px", display: "inline-block", border: "2px solid var(--hm-card)", borderRadius: "50%" }}>
                  <Avatar name={currentUser.full_name} src={currentUser.avatar_url} size={64} />
                </div>
                <button
                  type="button"
                  onClick={() => setTab("profile")}
                  style={{ display: "block", width: "100%", background: "none", border: "none", cursor: "pointer", marginTop: "8px", padding: 0 }}
                >
                  <div style={{ fontSize: "16px", fontWeight: 600, color: "var(--hm-text)" }}>{currentUser.full_name}</div>
                </button>
                <div className="hm-text-secondary" style={{ marginTop: "2px" }}>
                  {currentUser.headline || `${currentUser.department || "Student"} • ${currentUser.college || "University"}`}
                </div>
                <hr className="hm-divider" />
                <div style={{ textAlign: "left", fontSize: "12px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }}>
                    <span className="hm-text-secondary">Profile completion</span>
                    <strong style={{ color: "var(--hm-primary)" }}>{profileCompletionPct}%</strong>
                  </div>
                  <div style={{ height: "4px", backgroundColor: "var(--hm-divider)", borderRadius: "2px", overflow: "hidden", marginBottom: "10px" }}>
                    <div style={{ width: `${profileCompletionPct}%`, height: "100%", backgroundColor: "var(--hm-primary)" }} />
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }}>
                    <span className="hm-text-secondary">Active teams</span>
                    <strong>{myTeams.length}</strong>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span className="hm-text-secondary">Saved hackathons</span>
                    <strong>{savedHackathons.length}</strong>
                  </div>
                </div>
                {currentUser.skills?.length > 0 && (
                  <>
                    <hr className="hm-divider" />
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "4px" }}>
                      {currentUser.skills.slice(0, 5).map((sk, idx) => (
                        <SkillBadge key={idx} name={sk} />
                      ))}
                    </div>
                  </>
                )}
              </div>
            </aside>

            {/* Center Column: Community Feed */}
            <section>
              <CommunityPanel token={token} currentUser={currentUser} />
            </section>

            {/* Right Column: Recommendations & Deadlines */}
            <aside className="hm-right-rail" style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
              <div className="hm-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px" }}>
                  <h2 className="hm-card-title">Suggested Teammates</h2>
                  <button type="button" className="hm-btn-ghost" onClick={() => setTab("teammates")}>View all</button>
                </div>
                {recommendations.length === 0 ? (
                  <p className="hm-text-secondary">Add skills to your profile to see teammate matches.</p>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                    {recommendations.slice(0, 3).map((cand) => (
                      <div key={cand.user_id} style={{ display: "flex", gap: "10px", alignItems: "flex-start" }}>
                        <Avatar name={cand.full_name} size={40} />
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <div style={{ fontWeight: 600, fontSize: "13.5px" }}>{cand.full_name}</div>
                          <div className="hm-text-secondary" style={{ marginBottom: "4px" }}>
                            {cand.college || "Student"} • {cand.compatibility_score}% match
                          </div>
                          <button type="button" className="hm-btn-secondary" style={{ padding: "3px 10px", fontSize: "12px" }} onClick={() => setInspectedStudent(cand)}>
                            View
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="hm-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px" }}>
                  <h2 className="hm-card-title">Upcoming Hackathons</h2>
                  <button type="button" className="hm-btn-ghost" onClick={() => setTab("hackathons")}>Explore</button>
                </div>
                {hackathons.length === 0 ? (
                  <p className="hm-text-secondary">No published hackathons yet.</p>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                    {hackathons.slice(0, 4).map((h) => (
                      <div key={h.id} style={{ borderBottom: "1px solid var(--hm-divider)", paddingBottom: "8px" }}>
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedHackathon(h);
                            setTab("hackathons");
                          }}
                          style={{ background: "none", border: "none", padding: 0, textAlign: "left", cursor: "pointer", fontWeight: 600, fontSize: "13px", color: "var(--hm-text)" }}
                        >
                          {h.title}
                        </button>
                        <div className="hm-text-secondary">
                          {h.mode} • {getDeadlineCountdown(h.registration_deadline)}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </aside>
          </div>
        )}

        {/* MY NETWORK / FIND TEAMMATES */}
        {tab === "teammates" && (
          <div className="hm-two-col">
            <aside style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
              <div className="hm-card">
                <h2 className="hm-card-title" style={{ marginBottom: "10px" }}>Invitations</h2>
                <div style={{ fontSize: "13px", marginBottom: "8px" }}>
                  <strong>Received ({pendingReceived.length})</strong>
                </div>
                {pendingReceived.length === 0 ? (
                  <p className="hm-text-secondary">No pending invitations.</p>
                ) : (
                  pendingReceived.map((inv) => (
                    <div key={inv.id} style={{ padding: "8px", border: "1px solid var(--hm-divider)", borderRadius: "6px", marginBottom: "8px" }}>
                      <div style={{ fontSize: "12.5px", marginBottom: "6px" }}>
                        <strong>{inv.inviter_name}</strong> invited you to <strong>{inv.team_name}</strong>
                      </div>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button type="button" className="hm-btn-primary" style={{ padding: "4px 10px", fontSize: "12px" }} onClick={() => handleInviteDecision(inv.id, "accept")}>
                          <Check size={13} /> Accept
                        </button>
                        <button type="button" className="hm-btn-secondary" style={{ padding: "4px 10px", fontSize: "12px" }} onClick={() => handleInviteDecision(inv.id, "reject")}>
                          Ignore
                        </button>
                      </div>
                    </div>
                  ))
                )}
                {pendingSent.length > 0 && (
                  <>
                    <hr className="hm-divider" />
                    <div style={{ fontSize: "13px", marginBottom: "6px" }}><strong>Sent ({pendingSent.length})</strong></div>
                    {pendingSent.map((inv) => (
                      <div key={inv.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "12px", marginBottom: "6px" }}>
                        <span>{inv.invitee_name}</span>
                        <button type="button" className="hm-btn-ghost" onClick={() => handleInviteDecision(inv.id, "cancel")}>Withdraw</button>
                      </div>
                    ))}
                  </>
                )}
              </div>
            </aside>

            <section style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
              <div className="hm-card">
                <h1 className="hm-page-title" style={{ marginBottom: "4px" }}>Find Teammates</h1>
                <p className="hm-text-secondary" style={{ margin: "0 0 12px" }}>
                  Candidates ranked by complementary skills (35%), domain fit (25%), learning interests (15%), projects (15%), and availability (10%).
                </p>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "8px" }}>
                  <select value={matchFilters.team_id} onChange={(e) => setMatchFilters({ ...matchFilters, team_id: e.target.value })} className="hm-input">
                    <option value="">Match for My Profile</option>
                    {myTeams.map((t) => (
                      <option key={t.id} value={t.id}>Team: {t.name}</option>
                    ))}
                  </select>
                  <select value={matchFilters.domain} onChange={(e) => setMatchFilters({ ...matchFilters, domain: e.target.value })} className="hm-input">
                    <option value="">All Domains</option>
                    <option value="frontend">Frontend</option>
                    <option value="backend">Backend & Cloud</option>
                    <option value="ai">AI / ML</option>
                    <option value="design">UI/UX Design</option>
                  </select>
                  <input type="text" placeholder="Department..." value={matchFilters.department} onChange={(e) => setMatchFilters({ ...matchFilters, department: e.target.value })} className="hm-input" />
                  <input type="text" placeholder="Skill..." value={matchFilters.skill} onChange={(e) => setMatchFilters({ ...matchFilters, skill: e.target.value })} className="hm-input" />
                </div>
                {teamMissingDomains.length > 0 && (
                  <div className="hm-text-secondary" style={{ marginTop: "10px" }}>
                    <strong>Identified skill gaps:</strong> {teamMissingDomains.join(", ")}
                  </div>
                )}
              </div>

              {matchLoading ? (
                <LoadingSkeleton count={4} height={150} />
              ) : recommendations.length === 0 ? (
                <EmptyState title="No matching teammates found" description="Try adjusting your domain, department, or skill filters." />
              ) : (
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: "12px" }}>
                  {recommendations.map((cand) => (
                    <div key={cand.user_id} className="hm-card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
                      <div>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "8px" }}>
                          <Avatar name={cand.full_name} size={52} />
                          <CompatibilityScore score={cand.compatibility_score} />
                        </div>
                        <div style={{ fontWeight: 600, fontSize: "15px" }}>{cand.full_name}</div>
                        <div className="hm-text-secondary" style={{ marginBottom: "8px" }}>
                          {cand.college || "Student"} {cand.department ? `• ${cand.department}` : ""}
                        </div>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: "4px", marginBottom: "10px" }}>
                          {cand.skills.slice(0, 5).map((s) => (
                            <SkillBadge key={s.id} name={s.name} />
                          ))}
                        </div>
                        <div className="hm-text-secondary" style={{ marginBottom: "12px" }}>
                          {cand.recommendation_reasons[0]}
                        </div>
                      </div>
                      <div style={{ display: "flex", gap: "8px" }}>
                        <button type="button" className="hm-btn-secondary" style={{ flex: 1 }} onClick={() => setInspectedStudent(cand)}>
                          Profile
                        </button>
                        <button
                          type="button"
                          disabled={!cand.invite_eligible || Boolean(pendingActions[`invite:${cand.user_id}`])}
                          className="hm-btn-outline-blue"
                          style={{ flex: 1 }}
                          onClick={() => handleSendInvite(cand)}
                        >
                          <UserPlus size={14} />{" "}
                          {pendingActions[`invite:${cand.user_id}`]
                            ? "Sending..."
                            : cand.invite_eligible
                              ? "Invite"
                              : "Invited"}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        )}

        {/* HACKATHONS (LINKEDIN JOBS-INSPIRED SPLIT VIEW) */}
        {tab === "hackathons" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            <div className="hm-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "12px" }}>
                <div>
                  <h1 className="hm-page-title">Hackathon Discovery</h1>
                  <span className="hm-text-secondary">Filter opportunities, save deadlines, and form teams</span>
                </div>
                <div style={{ display: "flex", gap: "8px" }}>
                  <button
                    type="button"
                    className={showSavedOnly ? "hm-btn-primary" : "hm-btn-secondary"}
                    onClick={() => setShowSavedOnly(!showSavedOnly)}
                  >
                    <Bookmark size={14} /> Saved ({savedHackathons.length})
                  </button>
                  <button type="button" className="hm-btn-secondary" onClick={() => loadHackathons(token)}>
                    <RefreshCw size={14} /> Refresh
                  </button>
                </div>
              </div>

              {!showSavedOnly && (
                <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
                  <div style={{ position: "relative", flex: 2, minWidth: "180px" }}>
                    <Search size={15} style={{ position: "absolute", left: "10px", top: "10px", color: "var(--hm-text-muted)" }} />
                    <input
                      type="text"
                      placeholder="Search hackathons..."
                      value={hackFilters.search}
                      onChange={(e) => setHackFilters({ ...hackFilters, search: e.target.value })}
                      className="hm-input"
                      style={{ paddingLeft: "32px" }}
                    />
                  </div>
                  <input type="text" placeholder="Domain" value={hackFilters.domain} onChange={(e) => setHackFilters({ ...hackFilters, domain: e.target.value })} className="hm-input" style={{ flex: 1, minWidth: "110px" }} />
                  <select value={hackFilters.mode} onChange={(e) => setHackFilters({ ...hackFilters, mode: e.target.value })} className="hm-input" style={{ flex: 1, minWidth: "110px" }}>
                    <option value="">All modes</option>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                    <option value="hybrid">Hybrid</option>
                  </select>
                  <select value={hackFilters.is_free} onChange={(e) => setHackFilters({ ...hackFilters, is_free: e.target.value })} className="hm-input" style={{ flex: 1, minWidth: "100px" }}>
                    <option value="">Any fee</option>
                    <option value="true">Free</option>
                    <option value="false">Paid</option>
                  </select>
                  <select value={hackFilters.sort_by} onChange={(e) => setHackFilters({ ...hackFilters, sort_by: e.target.value })} className="hm-input" style={{ flex: 1, minWidth: "130px" }}>
                    <option value="deadline">Sort: Deadline</option>
                    <option value="event_start">Sort: Event start</option>
                    <option value="title">Sort: Title</option>
                  </select>
                  <label style={{ display: "flex", alignItems: "center", gap: "5px", fontSize: "13px" }}>
                    <input type="checkbox" checked={hackFilters.upcoming_only} onChange={(e) => setHackFilters({ ...hackFilters, upcoming_only: e.target.checked })} />
                    Open only
                  </label>
                </div>
              )}
            </div>

            {recommendedHackathons.length > 0 && !showSavedOnly && (
              <div className="hm-card">
                <h2 className="hm-card-title" style={{ marginBottom: "10px" }}>Recommended for your skills</h2>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "10px" }}>
                  {recommendedHackathons.map((rec) => (
                    <button
                      key={rec.id}
                      type="button"
                      className="hm-list-row-btn"
                      style={{ padding: "10px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}
                      onClick={() => setSelectedHackathon(rec)}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }}>
                        <span className="hm-badge">{rec.mode}</span>
                        <CompatibilityScore score={rec.match_score} />
                      </div>
                      <div style={{ fontWeight: 600, fontSize: "13.5px" }}>{rec.title}</div>
                      <div className="hm-text-secondary">{rec.recommendation_reason}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {displayedHackathons.length === 0 ? (
              <EmptyState title="No hackathons found" description="Adjust your filters or save hackathons to track them here." />
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: "16px", alignItems: "start" }}>
                {/* Left List */}
                <div className="hm-card-flush" style={{ maxHeight: "620px", overflowY: "auto" }}>
                  {displayedHackathons.map((h) => {
                    const isSelected = selectedHackathon?.id === h.id;
                    const isSaved = savedHackathons.some((s) => s.id === h.id);
                    return (
                      <button
                        key={h.id}
                        type="button"
                        className="hm-list-row-btn"
                        aria-current={isSelected ? "true" : undefined}
                        onClick={() => setSelectedHackathon(h)}
                        style={{
                          borderLeft: isSelected ? "3px solid var(--hm-primary)" : "3px solid transparent",
                          backgroundColor: isSelected ? "var(--hm-badge-bg)" : "var(--hm-card)",
                        }}
                      >
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "8px" }}>
                          <div style={{ fontWeight: 600, fontSize: "15px", color: "var(--hm-primary)" }}>{h.title}</div>
                          {isSaved && <Bookmark size={14} style={{ color: "var(--hm-primary)", flexShrink: 0 }} />}
                        </div>
                        <div className="hm-text-secondary" style={{ margin: "4px 0" }}>
                          {h.platform} • {h.mode} {h.domain ? `• ${h.domain}` : ""}
                        </div>
                        <div className="hm-text-secondary" style={{ color: "var(--hm-success)", fontWeight: 500 }}>
                          {getDeadlineCountdown(h.registration_deadline)}
                        </div>
                      </button>
                    );
                  })}
                </div>

                {/* Right Detail Pane */}
                {selectedHackathon && (
                  <div className="hm-card">
                    <h2 style={{ fontSize: "20px", fontWeight: 700, margin: "0 0 8px" }}>{selectedHackathon.title}</h2>
                    <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginBottom: "14px" }}>
                      <span className="hm-badge">{selectedHackathon.platform}</span>
                      <span className="hm-badge hm-badge-neutral">{selectedHackathon.mode}</span>
                      {selectedHackathon.domain && <span className="hm-badge hm-badge-neutral">{selectedHackathon.domain}</span>}
                      {selectedHackathon.eligibility && <span className="hm-badge hm-badge-neutral">{selectedHackathon.eligibility}</span>}
                      <span className="hm-badge hm-badge-success">
                        <Calendar size={12} /> {getDeadlineCountdown(selectedHackathon.registration_deadline)}
                      </span>
                    </div>

                    <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "16px" }}>
                      <a href={getExactHackathonUrl(selectedHackathon)} target="_blank" rel="noreferrer" className="hm-btn-primary" style={{ textDecoration: "none" }}>
                        Apply <ExternalLink size={14} />
                      </a>
                      <button type="button" className="hm-btn-outline-blue" onClick={() => setFormingHackathon(selectedHackathon)}>
                        <Plus size={15} /> Form Team
                      </button>
                      <button
                        type="button"
                        className="hm-btn-secondary"
                        disabled={Boolean(pendingActions[`save:${selectedHackathon.id}`])}
                        onClick={() => handleToggleSaveHackathon(selectedHackathon.id)}
                      >
                        <Bookmark size={14} />{" "}
                        {pendingActions[`save:${selectedHackathon.id}`]
                          ? "Saving..."
                          : savedHackathons.some((s) => s.id === selectedHackathon.id)
                            ? "Saved"
                            : "Save"}
                      </button>
                    </div>

                    <hr className="hm-divider" />
                    <h3 className="hm-card-title" style={{ marginBottom: "8px" }}>About the hackathon</h3>
                    <p style={{ fontSize: "14px", color: "var(--hm-text-secondary)", margin: "0 0 12px" }}>
                      {selectedHackathon.description || "No description provided."}
                    </p>
                    <div className="hm-text-secondary">
                      <strong>Registration Deadline:</strong>{" "}
                      {selectedHackathon.registration_deadline
                        ? new Date(selectedHackathon.registration_deadline).toLocaleString()
                        : "Not announced"}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* TEAMS & WORKSPACE */}
        {tab === "workspace" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            {myTeams.length === 0 ? (
              <EmptyState
                title="No active teams yet"
                description="Form a team from the Hackathons tab or join an open team below."
                actionLabel="Browse Hackathons"
                onAction={() => setTab("hackathons")}
              />
            ) : (
              <>
                {myTeams.length > 1 && (
                  <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                    {myTeams.map((t) => (
                      <button
                        key={t.id}
                        type="button"
                        className={t.id === activeTeam?.id ? "hm-btn-primary" : "hm-btn-secondary"}
                        onClick={() => setActiveTeamId(t.id)}
                      >
                        {t.name}
                      </button>
                    ))}
                  </div>
                )}

                {activeTeam && (
                  <>
                    <div className="hm-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px" }}>
                      <div>
                        <span className="hm-badge">{activeTeam.hackathon_title || "Hackathon Team"}</span>
                        <h1 className="hm-page-title" style={{ margin: "6px 0 4px" }}>{activeTeam.name}</h1>
                        <p className="hm-text-secondary" style={{ margin: 0 }}>{activeTeam.description || "No description provided."}</p>
                      </div>
                      <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                        <span className="hm-badge hm-badge-neutral">{activeTeam.member_count} / {activeTeam.max_size} members</span>
                        <button type="button" className="hm-btn-secondary" onClick={() => handleLeaveTeam(activeTeam.id)}>Leave</button>
                        {activeTeam.owner_id === currentUser.id && (
                          <button type="button" className="hm-btn-danger" onClick={() => handleDeleteTeam(activeTeam)}>
                            <Trash2 size={14} /> Delete
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="hm-card">
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px", flexWrap: "wrap", gap: "8px" }}>
                        <h2 className="hm-section-title">Team Skill Coverage</h2>
                        <span className="hm-badge">
                          {skillMatrix.missing.length > 0 ? `Gaps: ${skillMatrix.missing.join(", ")}` : "Balanced coverage"}
                        </span>
                      </div>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "12px" }}>
                        {Object.entries(PILLARS).map(([key, pillar]) => {
                          const pct = skillMatrix[key] || 0;
                          return (
                            <div key={key} style={{ padding: "10px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}>
                              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", fontWeight: 600 }}>
                                <span>{pillar.title}</span>
                                <span>{pct}%</span>
                              </div>
                              <div style={{ height: "6px", backgroundColor: "var(--hm-divider)", borderRadius: "4px", marginTop: "6px", overflow: "hidden" }}>
                                <div style={{ width: `${pct}%`, height: "100%", backgroundColor: pillar.color }} />
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "16px" }}>
                      <div className="hm-card">
                        <h2 className="hm-section-title" style={{ marginBottom: "10px" }}>Members ({activeTeam.members.length})</h2>
                        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                          {activeTeam.members.map((m) => (
                            <div key={m.user_id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "8px", borderBottom: "1px solid var(--hm-divider)" }}>
                              <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                                <Avatar name={m.full_name} size={36} />
                                <div>
                                  <div style={{ fontWeight: 600, fontSize: "13.5px" }}>{m.full_name}</div>
                                  <div className="hm-text-secondary">{m.role} • {m.college || "Student"}</div>
                                </div>
                              </div>
                              <div style={{ display: "flex", gap: "8px", fontSize: "12px" }}>
                                {m.github_url && <a href={m.github_url} target="_blank" rel="noreferrer">GitHub</a>}
                                {m.linkedin_url && <a href={m.linkedin_url} target="_blank" rel="noreferrer">LinkedIn</a>}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="hm-card" style={{ display: "flex", flexDirection: "column", height: "360px" }}>
                        <h2 className="hm-section-title" style={{ marginBottom: "10px" }}>Team Chat</h2>
                        <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: "8px", marginBottom: "10px" }}>
                          {teamMessages.length === 0 && (
                            <p className="hm-text-secondary">No messages yet. Start the discussion.</p>
                          )}
                          {teamMessages.map((msg) => (
                            <div
                              key={msg.id}
                              style={{
                                alignSelf: msg.sender_id === currentUser.id ? "flex-end" : "flex-start",
                                backgroundColor: msg.sender_id === currentUser.id ? "var(--hm-primary)" : "var(--hm-surface)",
                                color: msg.sender_id === currentUser.id ? "#FFFFFF" : "var(--hm-text)",
                                border: msg.sender_id === currentUser.id ? "none" : "1px solid var(--hm-divider)",
                                padding: "8px 12px",
                                borderRadius: "10px",
                                maxWidth: "80%",
                                fontSize: "13.5px",
                              }}
                            >
                              <div style={{ fontSize: "11px", opacity: 0.85, fontWeight: 600 }}>{msg.sender_name}</div>
                              <div>{msg.content}</div>
                            </div>
                          ))}
                        </div>
                        <form onSubmit={handleSendChat} style={{ display: "flex", gap: "8px" }}>
                          <input type="text" placeholder="Write a message..." value={chatInput} onChange={(e) => setChatInput(e.target.value)} className="hm-input" />
                          <button type="submit" className="hm-btn-primary">
                            <Send size={14} /> Send
                          </button>
                        </form>
                      </div>
                    </div>

                    <div className="hm-card">
                      <h2 className="hm-section-title" style={{ display: "flex", alignItems: "center", gap: "6px", marginBottom: "12px" }}>
                        <Lightbulb size={18} /> Project Ideas ({teamIdeas.length})
                      </h2>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "16px" }}>
                        <form onSubmit={handleCreateIdea} style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                          <input type="text" required minLength={2} placeholder="Idea title" value={newIdea.title} onChange={(e) => setNewIdea({ ...newIdea, title: e.target.value })} className="hm-input" />
                          <input type="text" placeholder="Tech stack" value={newIdea.tech_stack} onChange={(e) => setNewIdea({ ...newIdea, tech_stack: e.target.value })} className="hm-input" />
                          <textarea required minLength={2} rows={3} placeholder="Describe the solution..." value={newIdea.description} onChange={(e) => setNewIdea({ ...newIdea, description: e.target.value })} className="hm-input" />
                          <button type="submit" className="hm-btn-primary">Save Idea</button>
                        </form>
                        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                          {teamIdeas.map((idea) => (
                            <div key={idea.id} style={{ padding: "10px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}>
                              <div style={{ display: "flex", justifyContent: "space-between" }}>
                                <strong>{idea.title}</strong>
                                <span className="hm-badge">{idea.status}</span>
                              </div>
                              <p style={{ fontSize: "13px", color: "var(--hm-text-secondary)", margin: "4px 0" }}>{idea.description}</p>
                              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                <span className="hm-text-secondary">by {idea.creator_name}</span>
                                {(idea.creator_id === currentUser.id || activeTeam.owner_id === currentUser.id) && (
                                  <div style={{ display: "flex", gap: "6px" }}>
                                    <button type="button" className="hm-btn-secondary" onClick={() => handleToggleIdeaStatus(idea)}>
                                      {idea.status === "selected" ? "Unselect" : "Select"}
                                    </button>
                                    <button type="button" className="hm-btn-ghost" style={{ color: "var(--hm-danger)" }} onClick={() => handleDeleteIdea(idea.id)}>
                                      <Trash2 size={14} />
                                    </button>
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </>
                )}
              </>
            )}

            {openTeamsToJoin.length > 0 && (
              <div className="hm-card">
                <h2 className="hm-section-title" style={{ marginBottom: "12px" }}>Open Teams to Join</h2>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: "12px" }}>
                  {openTeamsToJoin.map((t) => (
                    <div key={t.id} style={{ padding: "12px", border: "1px solid var(--hm-divider)", borderRadius: "6px" }}>
                      <span className="hm-badge">{t.hackathon_title || "Hackathon"}</span>
                      <div style={{ fontWeight: 600, margin: "6px 0 4px" }}>{t.name}</div>
                      <div className="hm-text-secondary" style={{ marginBottom: "10px" }}>{t.description || "Looking for teammates."}</div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <span className="hm-text-secondary">{t.member_count}/{t.max_size} members</span>
                        <button type="button" disabled={t.member_count >= t.max_size} className="hm-btn-outline-blue" onClick={() => handleJoinTeam(t.id)}>
                          {t.member_count >= t.max_size ? "Full" : "Join"}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "community" && <CommunityPanel token={token} currentUser={currentUser} />}
        <Suspense fallback={<LoadingSkeleton count={3} height={110} />}>
          {tab === "notifications" && <NotificationsPanel token={token} onUnreadChange={setUnreadNotifications} />}
          {tab === "profile" && <ProfilePanel token={token} currentUser={currentUser} onUserUpdated={setCurrentUser} />}
          {tab === "admin" && <AdminPanel token={token} currentUser={currentUser} onHackathonsChanged={() => loadHackathons(token)} />}
        </Suspense>
      </main>

      <ToastRegion notice={statusNotice} onDismiss={() => setStatusNotice({ type: "", text: "" })} />

      <ConfirmationDialog
        open={confirmState.open}
        title={confirmState.title}
        message={confirmState.message}
        confirmLabel={confirmState.confirmLabel}
        destructive
        onConfirm={confirmState.onConfirm}
        onCancel={() => setConfirmState((prev) => ({ ...prev, open: false }))}
      />

      {/* FORM TEAM MODAL */}
      <ModalDialog
        open={Boolean(formingHackathon)}
        title={formingHackathon ? `Create Team — ${formingHackathon.title}` : ""}
        onClose={() => setFormingHackathon(null)}
        maxWidth="460px"
      >
        {formingHackathon && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleCreateSquad(
                formingHackathon,
                e.target.squadName.value,
                e.target.problem.value,
                e.target.maxSize.value
              );
            }}
          >
            <label className="hm-label">Team Name</label>
            <input type="text" name="squadName" defaultValue={`${formingHackathon.title.slice(0, 16)} Team`} required minLength={2} className="hm-input" />
            <label className="hm-label">Description / Track</label>
            <input type="text" name="problem" required placeholder="Track or project focus..." className="hm-input" />
            <label className="hm-label">Maximum Size (2-10)</label>
            <input type="number" name="maxSize" min={2} max={10} defaultValue={4} required className="hm-input" />
            <div style={{ display: "flex", gap: "8px", marginTop: "16px" }}>
              <button type="submit" className="hm-btn-primary">Create Team</button>
              <button type="button" className="hm-btn-secondary" onClick={() => setFormingHackathon(null)}>Cancel</button>
            </div>
          </form>
        )}
      </ModalDialog>

      {/* INSPECT STUDENT MODAL */}
      <ModalDialog
        open={Boolean(inspectedStudent)}
        title={inspectedStudent?.full_name || "Student Profile"}
        onClose={() => setInspectedStudent(null)}
        maxWidth="480px"
      >
        {inspectedStudent && (
          <>
            <div style={{ display: "flex", gap: "10px", alignItems: "center", marginBottom: "10px" }}>
              <Avatar name={inspectedStudent.full_name} size={48} />
              <div className="hm-text-secondary">
                {inspectedStudent.college || "Student"} {inspectedStudent.department ? `• ${inspectedStudent.department}` : ""}
              </div>
            </div>
            <p style={{ fontSize: "14px", color: "var(--hm-text-secondary)" }}>
              {inspectedStudent.bio || "No bio provided."}
            </p>
            <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginBottom: "12px" }}>
              {(inspectedStudent.skills || []).map((s) => (
                <SkillBadge key={s.id || s.name || s} name={s.name || s} />
              ))}
            </div>
            <div style={{ display: "flex", gap: "10px", marginBottom: "14px", flexWrap: "wrap" }}>
              {inspectedStudent.github_url && (
                <a href={inspectedStudent.github_url} target="_blank" rel="noreferrer" className="hm-btn-secondary" style={{ textDecoration: "none" }}>
                  GitHub <ExternalLink size={13} />
                </a>
              )}
              {inspectedStudent.linkedin_url && (
                <a href={inspectedStudent.linkedin_url} target="_blank" rel="noreferrer" className="hm-btn-secondary" style={{ textDecoration: "none" }}>
                  LinkedIn <ExternalLink size={13} />
                </a>
              )}
              {inspectedStudent.linkedin_url && <VerificationBadge label="LinkedIn profile linked" verified />}
            </div>
            <div style={{ display: "flex", gap: "8px", justifyContent: "flex-end" }}>
              <button type="button" className="hm-btn-secondary" onClick={() => setInspectedStudent(null)}>Close</button>
              <button
                type="button"
                className="hm-btn-primary"
                onClick={() => {
                  handleSendInvite(inspectedStudent);
                  setInspectedStudent(null);
                }}
              >
                <UserPlus size={14} /> Send Invite
              </button>
            </div>
          </>
        )}
      </ModalDialog>
    </div>
  );
}
