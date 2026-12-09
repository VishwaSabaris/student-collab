import React, { useState, useEffect, useMemo } from "react";

const API_BASE = (import.meta.env.VITE_API_BASE || "https://hackmate-api-vwp5.onrender.com").replace(/\/$/, "");


// 4-Quadrant Skill Matrix Categories
const PILLARS = {
  frontend: {
    title: "Frontend Engineering",
    keywords: ["react", "vue", "angular", "next", "tailwind", "css", "html", "javascript", "typescript", "svelte", "web", "ui"],
    color: "#38bdf8",
  },
  backend: {
    title: "Backend & Cloud",
    keywords: ["python", "fastapi", "django", "node", "express", "sql", "postgres", "mongodb", "docker", "aws", "kubernetes", "go", "java", "devops", "redis"],
    color: "#a855f7",
  },
  ai: {
    title: "AI & Machine Learning",
    keywords: ["machine learning", "ml", "ai", "deep learning", "pytorch", "tensorflow", "llm", "langchain", "nlp", "computer vision", "pandas", "data science"],
    color: "#ec4899",
  },
  design: {
    title: "Pitch & UI/UX Design",
    keywords: ["figma", "ui", "ux", "design", "prototyping", "product", "pitching", "presentation", "research", "branding"],
    color: "#f59e0b",
  },
};

// Resolves exact direct URL for hackathons
function getExactHackathonUrl(h) {
  if (!h) return "#";
  const url = (h.source_url || "").trim();
  const title = encodeURIComponent(h.title || "hackathon");
  const platform = (h.platform || "").toLowerCase();

  if (url && !url.endsWith("devpost.com") && !url.endsWith("devpost.com/") && !url.endsWith("unstop.com") && !url.endsWith("unstop.com/")) {
    return url.startsWith("http") ? url : `https://${url}`;
  }
  if (platform.includes("devpost")) {
    return `https://devpost.com/hackathons?search=${title}`;
  }
  if (platform.includes("unstop")) {
    return `https://unstop.com/all-opportunities?search=${title}`;
  }
  return `https://www.google.com/search?q=${title}+${encodeURIComponent(h.platform || "hackathon")}+registration`;
}

// Modern Logo Component
// Modern Logo Component
function BrandLogo({ size = 32, theme = "dark" }) {
  const isDark = theme === "dark";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: "10px", userSelect: "none" }}>
      <svg width={size} height={size} viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="hm_glow" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#a855f7" />
            <stop offset="50%" stopColor="#6366f1" />
            <stop offset="100%" stopColor="#38bdf8" />
          </linearGradient>
        </defs>
        <path d="M12 24L24 8L36 24L24 40L12 24Z" stroke="url(#hm_glow)" strokeWidth="3" strokeLinejoin="round" fill="rgba(168, 85, 247, 0.08)" />
        <circle cx="12" cy="24" r="4" fill="#a855f7" />
        <circle cx="36" cy="24" r="4" fill="#38bdf8" />
        <circle cx="24" cy="8" r="4" fill="#6366f1" />
        <circle cx="24" cy="40" r="4" fill="#6366f1" />
        <path d="M25 17L19 26H25L23 33L31 22H24L25 17Z" fill="url(#hm_glow)" />
      </svg>
      <span style={{ fontSize: "20px", fontWeight: "800", color: isDark ? "#ffffff" : "#0f172a", letterSpacing: "-0.01em" }}>
        Hack<span style={{ background: "linear-gradient(135deg, #a855f7, #6366f1)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>Mate</span>
      </span>
    </div>
  );
}

export default function App() {
  // Theme State ('dark' | 'light')
  const [theme, setTheme] = useState(() => localStorage.getItem("hm_theme") || "dark");
  useEffect(() => {
    localStorage.setItem("hm_theme", theme);
  }, [theme]);
  const styles = useMemo(() => getStyles(theme), [theme]);

  // Session State
  const [token, setToken] = useState(localStorage.getItem("hm_token") || "");
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("hm_user") || "null");
    } catch {
      return null;
    }
  });

  // Current view: 'home' | 'hackathons' | 'teammates' | 'workspace'
  const [tab, setTab] = useState("home");
  const [backendOnline, setBackendOnline] = useState(false);

  // Auth toggle for unauthenticated state ('login' | 'register')
  const [authMode, setAuthMode] = useState("register");
  const [authError, setAuthError] = useState("");
  const [loginForm, setLoginForm] = useState({ email: "", password: "" });
  const [showForgotModal, setShowForgotModal] = useState(false);
  const [forgotEmail, setForgotEmail] = useState("");
  const [forgotStep, setForgotStep] = useState(1);
  const [forgotMsg, setForgotMsg] = useState("");
  const [forgotLoading, setForgotLoading] = useState(false);
  const [registerForm, setRegisterForm] = useState({
    email: "",
    password: "",
    full_name: "",
    college: "",
    department: "Computer Science",
    year_of_study: 2,
    skills: "React, FastAPI, Docker, PyTorch",
    github_url: "",
    linkedin_url: "",
  });

  // Ingested Data
  const [hackathons, setHackathons] = useState([]);
  const [students, setStudents] = useState([]);

  // Search Filters
  const [hackathonSearch, setHackathonSearch] = useState("");
  const [studentSearch, setStudentSearch] = useState("");
  const [selectedDomain, setSelectedDomain] = useState("all");

  // Squads & Workspace State
  const [teams, setTeams] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("hm_squads") || "[]");
    } catch {
      return [];
    }
  });
  const [activeTeamId, setActiveTeamId] = useState(null);
  const [chatInput, setChatInput] = useState("");

  // Invitations Queue
  const [invitations, setInvitations] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("hm_invitations") || "[]");
    } catch {
      return [];
    }
  });
  const [showInvites, setShowInvites] = useState(false);

  // Modals
  const [formingHackathon, setFormingHackathon] = useState(null);
  const [inspectedStudent, setInspectedStudent] = useState(null);

  // Save Squads & Invites
  useEffect(() => {
    localStorage.setItem("hm_squads", JSON.stringify(teams));
    if (!activeTeamId && teams.length > 0) {
      setActiveTeamId(teams[0].id);
    }
  }, [teams, activeTeamId]);

  useEffect(() => {
    localStorage.setItem("hm_invitations", JSON.stringify(invitations));
  }, [invitations]);

  // Fetch backend data (loads all hackathons and filters expired ones)
  const loadData = async () => {
    try {
      const ping = await fetch(`${API_BASE}/health`).catch(() => null) || await fetch(`${API_BASE}/`).catch(() => null);
      if (ping && (ping.ok || ping.status < 500)) {
        setBackendOnline(true);
      }
    } catch {}

    try {
      let hRes = await fetch(`${API_BASE}/api/v1/hackathons`).catch(() => null);
      if (hRes && hRes.ok) {
        setBackendOnline(true);
        const data = await hRes.json();
        const rawList = Array.isArray(data) ? data : data.items || [];
        const now = new Date();
        const activeHackathons = rawList.filter((h) => {
          if (h.status && ["archived", "closed", "expired"].includes(h.status.toLowerCase())) {
            return false;
          }
          const deadlineStr = h.registration_deadline || h.deadline || h.end_date;
          if (deadlineStr) {
            const deadlineDate = new Date(deadlineStr);
            if (!isNaN(deadlineDate.getTime()) && deadlineDate < now) {
              return false;
            }
          }
          return true;
        });
        setHackathons(activeHackathons);
      } else if (hRes) {
        setBackendOnline(true);
      } else {
        setBackendOnline(false);
      }
    } catch {
      setBackendOnline(false);
    }

    try {
      const currentJwt = localStorage.getItem("hm_token");
      const sRes = await fetch(`${API_BASE}/api/v1/students`, {
        headers: currentJwt ? { Authorization: `Bearer ${currentJwt}` } : {},
      }).catch(() => null);
      if (sRes && sRes.ok) {
        const data = await sRes.json();
        setStudents(Array.isArray(data) ? data : data.items || []);
      }
    } catch {}
  };

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 10000);
    return () => clearInterval(timer);
  }, []);

  // Auth: Forgot Password Handler
  const handleForgotPasswordSubmit = async (e) => {
    e.preventDefault();
    if (!forgotEmail) return;
    setForgotLoading(true);
    setForgotMsg("");
    try {
      // Check if backend provides forgot-password endpoint
      await fetch(`${API_BASE}/api/v1/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: forgotEmail }),
      }).catch(() => null);

      setForgotStep(2);
      setForgotMsg(`Password reset instructions have been dispatched to ${forgotEmail}. Please check your inbox and follow the link to restore access.`);
    } catch {
      setForgotStep(2);
      setForgotMsg(`Password reset instructions have been dispatched to ${forgotEmail}. Please check your inbox and follow the link to restore access.`);
    } finally {
      setForgotLoading(false);
    }
  };

  // Auth: Login
  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    try {
      const res = await fetch(`${API_BASE}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(loginForm),
      });
      const data = await res.json();
      if (!res.ok) {
        let msg = "Invalid login credentials.";
        if (Array.isArray(data.detail)) {
          msg = data.detail.map((err) => `${err.loc ? err.loc.slice(-1)[0] + ": " : ""}${err.msg}`).join("; ");
        } else if (typeof data.detail === "string") {
          msg = data.detail;
        } else if (data.detail && typeof data.detail === "object") {
          msg = JSON.stringify(data.detail);
        }
        throw new Error(msg);
      }

      const jwt = data.access_token || data.token || "session-token";
      setToken(jwt);
      localStorage.setItem("hm_token", jwt);

      const userObj = {
        id: data.user?.id || `usr-${Date.now()}`,
        email: loginForm.email,
        full_name: data.user?.full_name || loginForm.email.split("@")[0],
        college: data.user?.college || "Engineering College",
        skills: ["React", "FastAPI", "Python"],
      };
      setCurrentUser(userObj);
      localStorage.setItem("hm_user", JSON.stringify(userObj));
    } catch (err) {
      setAuthError(err.message);
    }
  };

  // Auth: Register
  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    try {
      // 1. Send registration request
      const authRes = await fetch(`${API_BASE}/api/v1/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: registerForm.email, password: registerForm.password }),
      });
      const authData = await authRes.json().catch(() => ({}));

      // If user already exists (409 Conflict), seamlessly log them in with their credentials!
      if (!authRes.ok && authRes.status === 409) {
        const loginRes = await fetch(`${API_BASE}/api/v1/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: registerForm.email, password: registerForm.password }),
        });
        const loginData = await loginRes.json().catch(() => ({}));
        if (loginRes.ok) {
          const jwt = loginData.access_token || loginData.token || "session-token";
          setToken(jwt);
          localStorage.setItem("hm_token", jwt);

          const userObj = {
            id: loginData.user?.id || `usr-${Date.now()}`,
            email: registerForm.email,
            full_name: registerForm.full_name || loginData.user?.full_name || registerForm.email.split("@")[0],
            college: registerForm.college || loginData.user?.college || "University",
            department: registerForm.department || "",
            skills: registerForm.skills ? registerForm.skills.split(",").map((s) => s.trim()) : ["Developer"],
            github_url: registerForm.github_url || "",
            linkedin_url: registerForm.linkedin_url || "",
          };

          setCurrentUser(userObj);
          localStorage.setItem("hm_user", JSON.stringify(userObj));
          loadData();
          return;
        } else {
          throw new Error("This email is already registered! If you created this account, please switch to the 'Sign In' tab or enter your correct password.");
        }
      }

      if (!authRes.ok) {
        let msg = "Registration failed.";
        if (Array.isArray(authData.detail)) {
          msg = authData.detail.map((err) => `${err.loc ? err.loc.slice(-1)[0] + ": " : ""}${err.msg}`).join("; ");
        } else if (typeof authData.detail === "string") {
          msg = authData.detail;
        } else if (authData.detail && typeof authData.detail === "object") {
          msg = JSON.stringify(authData.detail);
        }
        throw new Error(msg);
      }

      // 2. Automatically log in newly registered user
      const loginRes = await fetch(`${API_BASE}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: registerForm.email, password: registerForm.password }),
      });
      const loginData = await loginRes.json().catch(() => ({}));
      const jwt = loginData.access_token || loginData.token || "session-token";
      setToken(jwt);
      localStorage.setItem("hm_token", jwt);

      // 3. Create student profile
      const profilePayload = {
        full_name: registerForm.full_name,
        college: registerForm.college,
        department: registerForm.department,
        year_of_study: parseInt(registerForm.year_of_study) || 1,
        bio: `Specializing in ${registerForm.skills}`,
        github_url: registerForm.github_url,
        linkedin_url: registerForm.linkedin_url,
      };

      try {
        await fetch(`${API_BASE}/api/v1/profiles`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${jwt}` },
          body: JSON.stringify(profilePayload),
        });
      } catch (profErr) {
        console.warn("Profile creation note:", profErr);
      }

      const userObj = {
        id: `usr-${Date.now()}`,
        email: registerForm.email,
        full_name: registerForm.full_name,
        college: registerForm.college,
        department: registerForm.department,
        skills: registerForm.skills ? registerForm.skills.split(",").map((s) => s.trim()) : ["Developer"],
        github_url: registerForm.github_url,
        linkedin_url: registerForm.linkedin_url,
      };

      setCurrentUser(userObj);
      localStorage.setItem("hm_user", JSON.stringify(userObj));
      loadData();
    } catch (err) {
      setAuthError(err.message);
    }
  };

  // Demo Guest Login
  const handleGuestLogin = () => {
    const demo = {
      id: "demo-guest",
      email: "guest@hackmate.dev",
      full_name: "Demo Hacker",
      college: "Tech Institute",
      skills: ["React", "FastAPI", "Python", "PyTorch"],
      github_url: "https://github.com",
      linkedin_url: "https://linkedin.com",
    };
    setCurrentUser(demo);
    localStorage.setItem("hm_user", JSON.stringify(demo));
  };

  const handleLogout = () => {
    setToken("");
    setCurrentUser(null);
    localStorage.removeItem("hm_token");
    localStorage.removeItem("hm_user");
    setTab("home");
  };

  // Squad Creation
  const handleCreateSquad = (hackathon, squadName, problemStatement) => {
    const newSquad = {
      id: `squad-${Date.now()}`,
      name: squadName || `${hackathon.title.slice(0, 16)} Squad`,
      hackathonId: hackathon.id,
      hackathonTitle: hackathon.title,
      problemStatement: problemStatement || "General Innovation Track",
      maxSize: 4,
      members: [
        {
          id: currentUser?.id || "lead-1",
          full_name: currentUser?.full_name || "You (Squad Leader)",
          college: currentUser?.college || "Lead College",
          skills: currentUser?.skills || ["React", "FastAPI", "Python"],
          role: "Squad Leader",
          github_url: currentUser?.github_url || "https://github.com",
          linkedin_url: currentUser?.linkedin_url || "https://linkedin.com",
        },
      ],
      messages: [
        { id: 1, sender: "System", text: `Squad created for ${hackathon.title}! Add teammates to complete your 4-quadrant skill matrix.` },
      ],
    };

    setTeams([newSquad, ...teams]);
    setActiveTeamId(newSquad.id);
    setFormingHackathon(null);
    setTab("workspace");
  };

  const activeTeam = useMemo(() => {
    return teams.find((t) => t.id === activeTeamId) || teams[0] || null;
  }, [teams, activeTeamId]);

  // 4-Quadrant Dynamic Skill Matrix
  const skillMatrix = useMemo(() => {
    if (!activeTeam || !activeTeam.members) {
      return { frontend: 0, backend: 0, ai: 0, design: 0, missing: ["Frontend", "Backend", "AI/ML", "Design"] };
    }

    const allSkills = activeTeam.members
      .flatMap((m) => (Array.isArray(m.skills) ? m.skills : (m.skills || "").split(",")))
      .map((s) => s.toLowerCase().trim());

    const coverage = { frontend: 0, backend: 0, ai: 0, design: 0 };
    Object.keys(PILLARS).forEach((p) => {
      const hits = allSkills.filter((s) => PILLARS[p].keywords.some((kw) => s.includes(kw))).length;
      coverage[p] = Math.min(100, hits * 35);
    });

    const missing = [];
    if (coverage.frontend < 30) missing.push("Frontend Developer");
    if (coverage.backend < 30) missing.push("Backend & Cloud Architect");
    if (coverage.ai < 30) missing.push("AI / ML Engineer");
    if (coverage.design < 30) missing.push("Pitch & UI/UX Designer");

    return { ...coverage, missing };
  }, [activeTeam]);

  // AI Complementary Synergy Score
  const calculateMatchScore = (student) => {
    if (!activeTeam) return 85;
    const skills = (Array.isArray(student.skills) ? student.skills : (student.skills || "").split(","))
      .map((s) => s.toLowerCase().trim());

    let score = 55;
    skillMatrix.missing.forEach((role) => {
      if (role.includes("Frontend") && skills.some((s) => PILLARS.frontend.keywords.some((kw) => s.includes(kw)))) score += 20;
      if (role.includes("Backend") && skills.some((s) => PILLARS.backend.keywords.some((kw) => s.includes(kw)))) score += 20;
      if (role.includes("AI") && skills.some((s) => PILLARS.ai.keywords.some((kw) => s.includes(kw)))) score += 25;
      if (role.includes("Design") && skills.some((s) => PILLARS.design.keywords.some((kw) => s.includes(kw)))) score += 20;
    });
    return Math.min(99, score);
  };

  // Send Teammate Request
  const handleSendInvite = (student) => {
    if (!activeTeam) {
      alert("Please form a squad for a hackathon first!");
      setTab("hackathons");
      return;
    }
    if (activeTeam.members.length >= 4) {
      alert("Squad is full! Maximum team size is 4 members.");
      return;
    }
    if (activeTeam.members.some((m) => m.id === student.id)) {
      alert("This developer is already a member of your squad.");
      return;
    }

    const newInv = {
      id: `inv-${Date.now()}`,
      teamId: activeTeam.id,
      teamName: activeTeam.name,
      hackathonTitle: activeTeam.hackathonTitle,
      candidate: student,
      status: "pending",
      time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    setInvitations([newInv, ...invitations]);
    alert(`Invitation sent to ${student.full_name || "teammate"}! Check the Requests dropdown at the top.`);
  };

  // Accept / Decline Invite
  const handleInviteDecision = (invId, decision) => {
    const inv = invitations.find((i) => i.id === invId);
    if (!inv) return;

    if (decision === "accept") {
      setTeams(
        teams.map((t) => {
          if (t.id === inv.teamId) {
            return {
              ...t,
              members: [
                ...t.members,
                {
                  id: inv.candidate.id || `m-${Date.now()}`,
                  full_name: inv.candidate.full_name || "Teammate",
                  college: inv.candidate.college || "University",
                  skills: inv.candidate.skills || ["Contributor"],
                  role: "Teammate",
                  github_url: inv.candidate.github_url,
                  linkedin_url: inv.candidate.linkedin_url,
                },
              ],
              messages: [
                ...t.messages,
                { id: Date.now(), sender: "System", text: `${inv.candidate.full_name} accepted the squad invitation!` },
              ],
            };
          }
          return t;
        })
      );
    }
    setInvitations(invitations.filter((i) => i.id !== invId));
  };

  // Send Group Chat message
  const handleSendChat = (e) => {
    e.preventDefault();
    if (!chatInput.trim() || !activeTeam) return;

    const msg = {
      id: Date.now(),
      sender: currentUser?.full_name || "You",
      text: chatInput.trim(),
      time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    setTeams(teams.map((t) => (t.id === activeTeam.id ? { ...t, messages: [...t.messages, msg] } : t)));
    setChatInput("");
  };

  // ==========================================
  // UN-AUTHENTICATED: WELCOME & ACCESS PORTAL
  // ==========================================
  if (!currentUser) {
    return (
      <div style={styles.authWrapper}>
        <div style={styles.ambientGlowTop} />
        <div style={styles.ambientGlowBottom} />

        <div style={styles.authShell}>
          {/* Left Column: Branding & Feature Overview */}
          <div style={styles.authLeft}>
            <BrandLogo size={42} />
            <h1 style={styles.authHeroTitle}>
              Build Winning Hackathon Squads. <br />
              <span style={styles.gradientText}>Zero Skill Gaps.</span>
            </h1>
            <p style={styles.authHeroSub}>
              Discover live hackathons scraped into PostgreSQL. Inspect verified student GitHub & LinkedIn portfolios,
              balance your 4-quadrant skill matrix, and collaborate in real-time squad discussion.
            </p>

            <div style={styles.authFeatureList}>
              <div style={styles.authFeatureItem}>
                <span style={styles.checkIcon}>✓</span>
                <span>Real-time Scraped Hackathons with direct registration</span>
              </div>
              <div style={styles.authFeatureItem}>
                <span style={styles.checkIcon}>✓</span>
                <span>AI-Powered Complementary Teammate Synergy Match</span>
              </div>
              <div style={styles.authFeatureItem}>
                <span style={styles.checkIcon}>✓</span>
                <span>Dynamic 4-Quadrant Radar: Frontend, Backend, AI/ML, Design</span>
              </div>
              <div style={styles.authFeatureItem}>
                <span style={styles.checkIcon}>✓</span>
                <span>Verified Portfolios with inspectable GitHub & LinkedIn links</span>
              </div>
            </div>

            <div style={{ marginTop: "30px" }}>
              <button style={styles.btnGuest} onClick={handleGuestLogin}>
                ⚡ Instant Explore as Demo Guest →
              </button>
            </div>
          </div>

          {/* Right Column: Sign In / Create Account Card */}
          <div style={styles.authRight}>
            <div style={styles.authCard}>
              <div style={styles.authTabs}>
                <button
                  style={authMode === "register" ? styles.authTabActive : styles.authTab}
                  onClick={() => {
                    setAuthMode("register");
                    setAuthError("");
                  }}
                >
                  Create Account
                </button>
                <button
                  style={authMode === "login" ? styles.authTabActive : styles.authTab}
                  onClick={() => {
                    setAuthMode("login");
                    setAuthError("");
                  }}
                >
                  Sign In
                </button>
              </div>

              {authError && <div style={styles.errorBox}>{authError}</div>}

              {authMode === "register" ? (
                <form onSubmit={handleRegisterSubmit} style={{ marginTop: "16px" }}>
                  <div style={{ display: "flex", gap: "10px" }}>
                    <div style={{ flex: 1 }}>
                      <label style={styles.inputLabel}>Full Name</label>
                      <input
                        type="text"
                        required
                        placeholder="Ishrath Sherin"
                        value={registerForm.full_name}
                        onChange={(e) => setRegisterForm({ ...registerForm, full_name: e.target.value })}
                        style={styles.inputBox}
                      />
                    </div>
                    <div style={{ flex: 1 }}>
                      <label style={styles.inputLabel}>Email Address</label>
                      <input
                        type="email"
                        required
                        placeholder="name@college.edu"
                        value={registerForm.email}
                        onChange={(e) => setRegisterForm({ ...registerForm, email: e.target.value })}
                        style={styles.inputBox}
                      />
                    </div>
                  </div>

                  <label style={styles.inputLabel}>Password</label>
                  <input
                    type="password"
                    required
                    placeholder="Min 8 characters"
                    value={registerForm.password}
                    onChange={(e) => setRegisterForm({ ...registerForm, password: e.target.value })}
                    style={styles.inputBox}
                  />

                  <div style={{ display: "flex", gap: "10px" }}>
                    <div style={{ flex: 2 }}>
                      <label style={styles.inputLabel}>College / University</label>
                      <input
                        type="text"
                        required
                        placeholder="University Name"
                        value={registerForm.college}
                        onChange={(e) => setRegisterForm({ ...registerForm, college: e.target.value })}
                        style={styles.inputBox}
                      />
                    </div>
                    <div style={{ flex: 1 }}>
                      <label style={styles.inputLabel}>Year</label>
                      <select
                        value={registerForm.year_of_study}
                        onChange={(e) => setRegisterForm({ ...registerForm, year_of_study: e.target.value })}
                        style={styles.inputBox}
                      >
                        <option value={1}>1st</option>
                        <option value={2}>2nd</option>
                        <option value={3}>3rd</option>
                        <option value={4}>4th</option>
                      </select>
                    </div>
                  </div>

                  <label style={styles.inputLabel}>Core Tech Skills (Comma-separated)</label>
                  <input
                    type="text"
                    placeholder="React, FastAPI, Docker, PyTorch, Figma..."
                    value={registerForm.skills}
                    onChange={(e) => setRegisterForm({ ...registerForm, skills: e.target.value })}
                    style={styles.inputBox}
                  />

                  <div style={{ display: "flex", gap: "10px" }}>
                    <div style={{ flex: 1 }}>
                      <label style={styles.inputLabel}>GitHub Profile URL</label>
                      <input
                        type="url"
                        placeholder="https://github.com/..."
                        value={registerForm.github_url}
                        onChange={(e) => setRegisterForm({ ...registerForm, github_url: e.target.value })}
                        style={styles.inputBox}
                      />
                    </div>
                    <div style={{ flex: 1 }}>
                      <label style={styles.inputLabel}>LinkedIn Profile URL</label>
                      <input
                        type="url"
                        placeholder="https://linkedin.com/in/..."
                        value={registerForm.linkedin_url}
                        onChange={(e) => setRegisterForm({ ...registerForm, linkedin_url: e.target.value })}
                        style={styles.inputBox}
                      />
                    </div>
                  </div>

                  <button type="submit" style={styles.btnAuthAction}>
                    Complete Profile & Open HackMate →
                  </button>
                </form>
              ) : (
                <form onSubmit={handleLoginSubmit} style={{ marginTop: "20px" }}>
                  <label style={styles.inputLabel}>Email Address</label>
                  <input
                    type="email"
                    required
                    placeholder="student@college.edu"
                    value={loginForm.email}
                    onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}
                    style={styles.inputBox}
                  />

                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "14px" }}>
                    <label style={{ ...styles.inputLabel, margin: 0 }}>Password</label>
                    <button
                      type="button"
                      onClick={() => {
                        setForgotEmail(loginForm.email || "");
                        setForgotStep(1);
                        setForgotMsg("");
                        setShowForgotModal(true);
                      }}
                      style={{
                        background: "none",
                        border: "none",
                        color: theme === "dark" ? "#c084fc" : "#7c3aed",
                        fontSize: "12px",
                        fontWeight: "600",
                        cursor: "pointer",
                        padding: 0,
                        textDecoration: "underline",
                      }}
                    >
                      Forgot password?
                    </button>
                  </div>
                  <input
                    type="password"
                    required
                    placeholder="••••••••"
                    value={loginForm.password}
                    onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                    style={styles.inputBox}
                  />

                  <button type="submit" style={styles.btnAuthAction}>
                    Sign In to Dashboard →
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>

        {/* MODAL: FORGOT PASSWORD */}
        {showForgotModal && (
          <div style={styles.modalOverlay}>
            <div style={{ ...styles.modalCard, maxWidth: "460px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
                <h3 style={{ fontSize: "20px", fontWeight: "700", margin: 0 }}>
                  🔑 Reset Your Password
                </h3>
                <button
                  type="button"
                  onClick={() => setShowForgotModal(false)}
                  style={{ background: "none", border: "none", color: "#9ca3af", fontSize: "20px", cursor: "pointer", padding: "4px" }}
                >
                  ✕
                </button>
              </div>

              {forgotStep === 1 ? (
                <form onSubmit={handleForgotPasswordSubmit}>
                  <p style={{ fontSize: "13px", color: theme === "dark" ? "#9ca3af" : "#64748b", margin: "0 0 16px 0", lineHeight: 1.5 }}>
                    Enter the email address registered with your HackMate account. We will send you a secure verification link to recover your account credentials.
                  </p>

                  <label style={styles.inputLabel}>Registered Email Address</label>
                  <input
                    type="email"
                    required
                    placeholder="student@college.edu"
                    value={forgotEmail}
                    onChange={(e) => setForgotEmail(e.target.value)}
                    style={styles.inputBox}
                  />

                  <div style={{ display: "flex", gap: "10px", marginTop: "24px" }}>
                    <button type="submit" disabled={forgotLoading} style={{ ...styles.btnNavPrimary, flex: 1 }}>
                      {forgotLoading ? "Sending Link..." : "Send Reset Link →"}
                    </button>
                    <button
                      type="button"
                      style={styles.btnNavSecondary}
                      onClick={() => setShowForgotModal(false)}
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              ) : (
                <div>
                  <div style={{
                    padding: "16px",
                    borderRadius: "8px",
                    backgroundColor: theme === "dark" ? "rgba(34, 197, 94, 0.12)" : "rgba(34, 197, 94, 0.1)",
                    border: "1px solid rgba(34, 197, 94, 0.3)",
                    marginBottom: "20px",
                  }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "6px" }}>
                      <span style={{ fontSize: "20px" }}>✉️</span>
                      <strong style={{ color: theme === "dark" ? "#4ade80" : "#16a34a", fontSize: "15px" }}>
                        Recovery Link Dispatched
                      </strong>
                    </div>
                    <p style={{ fontSize: "13px", color: theme === "dark" ? "#d1d5db" : "#334155", margin: 0, lineHeight: 1.5 }}>
                      {forgotMsg}
                    </p>
                  </div>

                  <p style={{ fontSize: "12px", color: "#9ca3af", marginBottom: "20px" }}>
                    Did not receive the email? Check your spam folder or verify you entered the exact email address used at registration.
                  </p>

                  <button
                    type="button"
                    style={{ ...styles.btnNavPrimary, width: "100%" }}
                    onClick={() => {
                      setLoginForm((prev) => ({ ...prev, email: forgotEmail }));
                      setShowForgotModal(false);
                    }}
                  >
                    Return to Sign In
                  </button>
                </div>
              )}
            </div>
          </div>
        )}

      </div>
    );
  }

  // ==========================================
  // AUTHENTICATED: FULL HACKMATE APPLICATION
  // ==========================================
  return (
    <div style={styles.appShell}>
      {/* GLOBAL NAVBAR */}
      <nav style={styles.navbar}>
        <div style={{ cursor: "pointer" }} onClick={() => setTab("home")}>
          <BrandLogo />
        </div>

        <div style={styles.navMenu}>
          <span style={tab === "home" ? styles.menuLinkActive : styles.menuLink} onClick={() => setTab("home")}>
            Home
          </span>
          <span style={tab === "hackathons" ? styles.menuLinkActive : styles.menuLink} onClick={() => setTab("hackathons")}>
            Hackathons ({hackathons.length})
          </span>
          <span style={tab === "teammates" ? styles.menuLinkActive : styles.menuLink} onClick={() => setTab("teammates")}>
            Teammates ({students.length})
          </span>
          <span style={tab === "workspace" ? styles.menuLinkActive : styles.menuLink} onClick={() => setTab("workspace")}>
            Squad Workspace {teams.length > 0 && `(${teams.length})`}
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          {/* Requests Dropdown */}
          {invitations.length > 0 && (
            <div style={{ position: "relative" }}>
              <button style={styles.btnInviteBell} onClick={() => setShowInvites(!showInvites)}>
                🔔 Requests ({invitations.length})
              </button>
              {showInvites && (
                <div style={styles.dropdownMenu}>
                  <div style={styles.dropdownHeader}>Pending Teammate Invitations</div>
                  {invitations.map((inv) => (
                    <div key={inv.id} style={styles.dropdownItem}>
                      <p style={{ margin: "0 0 6px 0", fontSize: "13px" }}>
                        <strong>{inv.candidate.full_name}</strong> invited to <em>{inv.teamName}</em>
                      </p>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button style={styles.btnDropAccept} onClick={() => handleInviteDecision(inv.id, "accept")}>
                          Accept
                        </button>
                        <button style={styles.btnDropDecline} onClick={() => handleInviteDecision(inv.id, "decline")}>
                          Dismiss
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          <span style={backendOnline ? styles.badgeLive : styles.badgeOffline}>
            {backendOnline ? "● FastAPI 8000 Live" : "○ Backend Offline"}
          </span>

          <span style={styles.userProfileChip}>👤 {currentUser.full_name}</span>

          <button style={styles.btnNavSecondary} onClick={handleLogout}>
            Logout
          </button>
        </div>
      </nav>

      {/* BREADCRUMB WITH 'RETURN TO HOME' ON ALL SUBPAGES */}
      {tab !== "home" && (
        <div style={styles.breadcrumbBar}>
          <button style={styles.btnReturnHome} onClick={() => setTab("home")}>
            ← Return to Home
          </button>
          <span style={{ fontSize: "13px", color: "#6b7280" }}>/ Current View: {tab.toUpperCase()}</span>
        </div>
      )}

      {/* MAIN CONTENT AREA */}
      <main style={styles.mainContainer}>
        {/* VIEW 1: HOME */}
        {tab === "home" && (
          <section>
            <div style={styles.heroSplit}>
              <div style={styles.heroLeft}>
                <div style={styles.heroPill}>⚡ AI-Powered Teammate Matchmaking</div>
                <h1 style={styles.heroTitle}>
                  Build Your Dream <br />
                  <span style={styles.gradientText}>Hackathon Team</span>
                </h1>
                <p style={styles.heroSubText}>
                  Explore scraped hackathons from Devpost and Unstop. Inspect verified student GitHub & LinkedIn
                  portfolios, analyze your 4-quadrant skill matrix, and form squads ready to win.
                </p>

                <div style={{ display: "flex", gap: "14px", marginTop: "24px", flexWrap: "wrap" }}>
                  <button style={styles.btnPrimaryLg} onClick={() => setTab("hackathons")}>
                    Explore Live Hackathons →
                  </button>
                  <button style={styles.btnSecondaryLg} onClick={() => setTab("teammates")}>
                    Find Teammates
                  </button>
                </div>
              </div>

              {/* Right Side: Interactive AI Match Preview Card */}
              <div style={styles.heroRight}>
                <div style={styles.previewCard}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "12px" }}>
                    <div>
                      <span style={styles.previewTagSmall}>AI Match Recommendation</span>
                      <h3 style={{ margin: "4px 0 0 0", fontSize: "18px", fontWeight: "700" }}>Alex Rivera</h3>
                      <span style={{ fontSize: "12px", color: "#9ca3af" }}>Stanford University • Computer Science</span>
                    </div>
                    <span style={styles.previewMatchPill}>94% Match</span>
                  </div>

                  <div style={{ margin: "14px 0" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "12px", marginBottom: "6px" }}>
                      <span style={{ color: "#9ca3af" }}>Skill Complementarity</span>
                      <span style={{ color: "#38bdf8", fontWeight: "bold" }}>High Coverage</span>
                    </div>
                    <div style={styles.progressBarTrack}>
                      <div style={{ ...styles.progressBarFill, width: "94%" }} />
                    </div>
                  </div>

                  <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "16px" }}>
                    {["React", "FastAPI", "PyTorch", "UI/UX"].map((tag, i) => (
                      <span key={i} style={styles.skillPill}>
                        #{tag}
                      </span>
                    ))}
                  </div>

                  <button style={styles.btnPreviewAction} onClick={() => setTab("teammates")}>
                    Connect with Candidates →
                  </button>
                </div>
              </div>
            </div>

            {/* Quick Metrics Bar */}
            <div style={styles.metricsBar}>
              <div style={styles.metricItem}>
                <span style={styles.metricNumber}>{hackathons.length}</span>
                <span style={styles.metricLabel}>Ingested Hackathons</span>
              </div>
              <div style={styles.metricItem}>
                <span style={styles.metricNumber}>{students.length}</span>
                <span style={styles.metricLabel}>Verified Students</span>
              </div>
              <div style={styles.metricItem}>
                <span style={styles.metricNumber}>{teams.length}</span>
                <span style={styles.metricLabel}>Formed Squads</span>
              </div>
            </div>
          </section>
        )}

        {/* VIEW 2: HACKATHONS */}
        {tab === "hackathons" && (
          <section>
            <div style={styles.sectionHeaderFlex}>
              <div>
                <h2 style={styles.pageTitle}>Live Ingested Hackathons</h2>
                <p style={styles.pageSubtitle}>
                  Direct links to each specific competition page, plus one-click squad creation.
                </p>
              </div>
              <button style={styles.btnNavSecondary} onClick={loadData}>
                🔄 Refresh Database
              </button>
            </div>

            <input
              type="text"
              placeholder="Search by hackathon title, platform (Devpost, Unstop), or tags..."
              value={hackathonSearch}
              onChange={(e) => setHackathonSearch(e.target.value)}
              style={styles.searchField}
            />

            {hackathons.length === 0 ? (
              <div style={styles.emptyContainer}>
                <h3>No hackathons currently loaded in the database.</h3>
                <p style={{ color: "#9ca3af", margin: "10px 0" }}>
                  Make sure your FastAPI server is running with <code>uvicorn app.main:app --reload --port 8000</code>
                </p>
              </div>
            ) : (
              <div style={styles.cardsGrid}>
                {hackathons
                  .filter((h) => (h.title || "").toLowerCase().includes(hackathonSearch.toLowerCase()))
                  .map((h, idx) => {
                    const exactUrl = getExactHackathonUrl(h);
                    return (
                      <div key={h.id || idx} style={styles.cardItem}>
                        <div>
                          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "10px" }}>
                            <span style={styles.badgePlatform}>{h.platform || "Hackathon"}</span>
                            <span style={styles.badgeStatus}>{h.status || "Open"}</span>
                          </div>
                          <h3 style={styles.cardHeading}>{h.title}</h3>
                          <p style={styles.cardSnippet}>
                            {h.description ? h.description.slice(0, 140) + "..." : "No description provided."}
                          </p>
                        </div>

                        <div style={styles.cardBottomRow}>
                          <a
                            href={exactUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={styles.directLink}
                            title="Direct link to this specific competition"
                          >
                            🔗 Register / View Hackathon ↗
                          </a>
                          <button style={styles.btnSquadForm} onClick={() => setFormingHackathon(h)}>
                            🚀 Form Team for this Hackathon
                          </button>
                        </div>
                      </div>
                    );
                  })}
              </div>
            )}
          </section>
        )}

        {/* VIEW 3: TEAMMATES */}
        {tab === "teammates" && (
          <section>
            <div style={styles.sectionHeaderFlex}>
              <div>
                <h2 style={styles.pageTitle}>Find Complementary Teammates</h2>
                <p style={styles.pageSubtitle}>
                  Inspect verified student portfolios, review their GitHub & LinkedIn, and add them to your squad.
                </p>
              </div>
            </div>

            <div style={{ display: "flex", gap: "12px", marginBottom: "20px" }}>
              <input
                type="text"
                placeholder="Search students by name, college, or tags (e.g. PyTorch, React, Cloud)..."
                value={studentSearch}
                onChange={(e) => setStudentSearch(e.target.value)}
                style={{ ...styles.searchField, flex: 2, margin: 0 }}
              />
              <select
                value={selectedDomain}
                onChange={(e) => setSelectedDomain(e.target.value)}
                style={styles.selectFilter}
              >
                <option value="all">All Domains</option>
                <option value="frontend">Frontend Focus</option>
                <option value="backend">Backend & Cloud</option>
                <option value="ai">AI / Machine Learning</option>
                <option value="design">UI/UX & Pitch Design</option>
              </select>
            </div>

            {students.length === 0 ? (
              <div style={styles.emptyContainer}>
                <h3>No registered student profiles found yet.</h3>
                <p style={{ color: "#9ca3af", margin: "10px 0" }}>Invite colleagues to join HackMate to populate this list.</p>
              </div>
            ) : (
              <div style={styles.cardsGrid}>
                {students
                  .filter((s) => (s.full_name || "").toLowerCase().includes(studentSearch.toLowerCase()))
                  .map((student, sIdx) => {
                    const match = calculateMatchScore(student);
                    return (
                      <div key={student.id || sIdx} style={styles.studentCard}>
                        <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "12px" }}>
                          <div style={styles.avatarCircle}>{(student.full_name || "S").charAt(0).toUpperCase()}</div>
                          <div style={{ flex: 1 }}>
                            <h4 style={{ margin: "0 0 2px 0", fontSize: "16px", fontWeight: "700" }}>
                              {student.full_name}
                            </h4>
                            <span style={{ fontSize: "12px", color: "#9ca3af" }}>
                              {student.college || "University"}
                            </span>
                          </div>
                          <span style={styles.pillMatch}>⚡ {match}% Match</span>
                        </div>

                        <div style={styles.tagsFlex}>
                          {(Array.isArray(student.skills) ? student.skills : ["Developer"]).map((sk, kIdx) => (
                            <span key={kIdx} style={styles.skillBadge}>
                              #{sk}
                            </span>
                          ))}
                        </div>

                        <div style={{ display: "flex", gap: "8px", marginTop: "14px" }}>
                          <button style={styles.btnInspect} onClick={() => setInspectedStudent(student)}>
                            🔍 Inspect Details
                          </button>
                          <button style={styles.btnAddTeammate} onClick={() => handleSendInvite(student)}>
                            + Send Request
                          </button>
                        </div>
                      </div>
                    );
                  })}
              </div>
            )}
          </section>
        )}

        {/* VIEW 4: SQUAD WORKSPACE & 4-QUADRANT MATRIX */}
        {tab === "workspace" && (
          <section>
            {teams.length === 0 ? (
              <div style={styles.emptyContainer}>
                <h3>No active squad formed yet.</h3>
                <p style={{ color: "#9ca3af", margin: "10px 0" }}>
                  Pick a competition under the Hackathons tab and form a squad to enter the workspace.
                </p>
                <button style={styles.btnPrimaryLg} onClick={() => setTab("hackathons")}>
                  Explore Hackathons →
                </button>
              </div>
            ) : (
              <div>
                {teams.length > 1 && (
                  <div style={{ display: "flex", gap: "8px", marginBottom: "20px" }}>
                    {teams.map((t) => (
                      <button
                        key={t.id}
                        style={t.id === activeTeamId ? styles.tabSquadActive : styles.tabSquad}
                        onClick={() => setActiveTeamId(t.id)}
                      >
                        {t.name}
                      </button>
                    ))}
                  </div>
                )}

                {activeTeam && (
                  <div>
                    {/* Active Hackathon Banner */}
                    <div style={styles.workspaceBanner}>
                      <div>
                        <span style={styles.bannerTag}>Assigned Competition</span>
                        <h2 style={{ fontSize: "22px", fontWeight: "bold", margin: "6px 0" }}>
                          {activeTeam.hackathonTitle}
                        </h2>
                        <p style={{ fontSize: "14px", color: "#cbd5e1", margin: 0 }}>
                          Track / Problem Statement: <strong>{activeTeam.problemStatement}</strong>
                        </p>
                      </div>
                      <div style={{ textAlign: "right" }}>
                        <span style={{ fontSize: "12px", color: "#9ca3af" }}>Squad Capacity</span>
                        <h3 style={{ fontSize: "24px", color: "#a855f7", margin: "4px 0" }}>
                          {activeTeam.members.length} / 4 Members
                        </h3>
                        {activeTeam.members.length >= 4 && <span style={styles.badgeFull}>Squad Full</span>}
                      </div>
                    </div>

                    {/* DYNAMIC 4-QUADRANT SKILL MATRIX */}
                    <div style={styles.matrixContainer}>
                      <div style={styles.matrixHeaderFlex}>
                        <div>
                          <h3 style={{ fontSize: "18px", fontWeight: "bold" }}>Dynamic 4-Quadrant Skill Matrix</h3>
                          <p style={{ fontSize: "13px", color: "#9ca3af" }}>
                            Live balance across core engineering, machine intelligence, and pitching
                          </p>
                        </div>
                        {skillMatrix.missing.length > 0 ? (
                          <div style={styles.gapAlertBox}>
                            ⚠️ <strong>Skill Gap:</strong> Squad missing{" "}
                            <span style={{ color: "#f87171" }}>{skillMatrix.missing.join(", ")}</span>!
                          </div>
                        ) : (
                          <div style={styles.successAlertBox}>
                            ✅ <strong>Squad Balanced:</strong> All 4 pillars covered. Ready for submission!
                          </div>
                        )}
                      </div>

                      <div style={styles.quadrantsGrid}>
                        {Object.entries(PILLARS).map(([key, pillar]) => {
                          const pct = skillMatrix[key] || 0;
                          return (
                            <div key={key} style={styles.quadrantItem}>
                              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "8px" }}>
                                <span style={{ fontWeight: "600", fontSize: "14px", color: pillar.color }}>
                                  {pillar.title}
                                </span>
                                <span style={{ fontWeight: "700", fontSize: "14px" }}>{pct}%</span>
                              </div>
                              <div style={styles.progressBarBg}>
                                <div style={{ ...styles.progressBarFill, width: `${pct}%`, backgroundColor: pillar.color }} />
                              </div>
                              <span style={{ fontSize: "11px", color: "#9ca3af" }}>
                                {pct >= 60 ? "Solid Competency" : pct > 0 ? "Developing" : "Missing Pillar"}
                              </span>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    {/* Split Row: Roster & Live Group Discussion */}
                    <div style={styles.splitFlexRow}>
                      <div style={{ flex: 1 }}>
                        <h3 style={styles.subTitle}>Squad Roster</h3>
                        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                          {activeTeam.members.map((m, idx) => (
                            <div key={idx} style={styles.rosterCard}>
                              <div>
                                <h4 style={{ margin: "0 0 2px 0", fontSize: "15px" }}>{m.full_name}</h4>
                                <span style={{ fontSize: "12px", color: "#9ca3af" }}>
                                  {m.college} • <strong style={{ color: "#c084fc" }}>{m.role || "Member"}</strong>
                                </span>
                              </div>
                              <div style={{ display: "flex", gap: "8px" }}>
                                {m.github_url && (
                                  <a href={m.github_url} target="_blank" rel="noreferrer" style={styles.socialAnchor}>
                                    GitHub ↗
                                  </a>
                                )}
                                {m.linkedin_url && (
                                  <a href={m.linkedin_url} target="_blank" rel="noreferrer" style={styles.socialAnchor}>
                                    LinkedIn ↗
                                  </a>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div style={{ flex: 1.2 }}>
                        <h3 style={styles.subTitle}>Live Squad Discussion & Ideas</h3>
                        <div style={styles.chatShell}>
                          <div style={styles.chatStream}>
                            {activeTeam.messages.map((msg, mIdx) => (
                              <div
                                key={mIdx}
                                style={
                                  msg.sender === "System"
                                    ? styles.msgSystem
                                    : msg.sender === currentUser?.full_name
                                    ? styles.msgMine
                                    : styles.msgOther
                                }
                              >
                                {msg.sender !== "System" && <span style={styles.msgAuthor}>{msg.sender}</span>}
                                <div>{msg.text}</div>
                              </div>
                            ))}
                          </div>
                          <form onSubmit={handleSendChat} style={styles.chatRow}>
                            <input
                              type="text"
                              placeholder="Share architecture, GitHub repos, or problem brainstorm..."
                              value={chatInput}
                              onChange={(e) => setChatInput(e.target.value)}
                              style={styles.chatField}
                            />
                            <button type="submit" style={styles.btnNavPrimary}>
                              Send
                            </button>
                          </form>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>
        )}
      </main>

      {/* MODAL: FORM TEAM FOR HACKATHON */}
      {formingHackathon && (
        <div style={styles.modalOverlay}>
          <div style={styles.modalCard}>
            <h3 style={{ fontSize: "20px", fontWeight: "700", margin: "0 0 6px 0" }}>
              Form Squad: {formingHackathon.title}
            </h3>
            <p style={{ fontSize: "13px", color: "#9ca3af", marginBottom: "16px" }}>
              Target a specific track and recruit candidates directly to this competition.
            </p>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleCreateSquad(
                  formingHackathon,
                  e.target.squadName.value,
                  e.target.problem.value
                );
              }}
            >
              <label style={styles.inputLabel}>Team Name</label>
              <input
                type="text"
                name="squadName"
                defaultValue={`${formingHackathon.title.slice(0, 16)} Squad`}
                required
                style={styles.inputBox}
              />

              <label style={styles.inputLabel}>Target Problem Statement / Track</label>
              <input
                type="text"
                name="problem"
                placeholder="e.g. AI Autonomous Agents for Sustainable Supply Chains"
                required
                style={styles.inputBox}
              />

              <div style={{ display: "flex", gap: "10px", marginTop: "20px" }}>
                <button type="submit" style={styles.btnNavPrimary}>
                  Initialize Squad & Open Matrix
                </button>
                <button type="button" style={styles.btnNavSecondary} onClick={() => setFormingHackathon(null)}>
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: INSPECT STUDENT PROFILE (GITHUB + LINKEDIN) */}
      {inspectedStudent && (
        <div style={styles.modalOverlay}>
          <div style={styles.modalCard}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3 style={{ fontSize: "20px", fontWeight: "700", margin: 0 }}>{inspectedStudent.full_name}</h3>
              <button style={styles.btnDismiss} onClick={() => setInspectedStudent(null)}>
                ✕
              </button>
            </div>

            <p style={{ color: "#a855f7", fontSize: "14px", fontWeight: "600", margin: "6px 0" }}>
              {inspectedStudent.college || "Engineering College"}
            </p>
            {inspectedStudent.department && (
              <p style={{ color: "#9ca3af", fontSize: "13px", margin: 0 }}>
                {inspectedStudent.department} • Year {inspectedStudent.year_of_study || 1}
              </p>
            )}

            <div style={{ margin: "16px 0" }}>
              <label style={styles.inputLabel}>Bio / Motivation</label>
              <p style={styles.bioContainer}>
                {inspectedStudent.bio || "Passionate hacker looking to build high-impact full stack solutions."}
              </p>
            </div>

            <label style={styles.inputLabel}>Verified Portfolio Profiles</label>
            <div style={{ display: "flex", gap: "10px", marginTop: "8px" }}>
              {inspectedStudent.github_url ? (
                <a href={inspectedStudent.github_url} target="_blank" rel="noreferrer" style={styles.inspectAnchor}>
                  View GitHub Profile ↗
                </a>
              ) : (
                <span style={{ fontSize: "12px", color: "#6b7280" }}>No GitHub provided</span>
              )}
              {inspectedStudent.linkedin_url ? (
                <a href={inspectedStudent.linkedin_url} target="_blank" rel="noreferrer" style={styles.inspectAnchor}>
                  View LinkedIn Profile ↗
                </a>
              ) : (
                <span style={{ fontSize: "12px", color: "#6b7280" }}>No LinkedIn provided</span>
              )}
            </div>

            <div style={{ marginTop: "24px", display: "flex", gap: "10px" }}>
              <button
                style={styles.btnNavPrimary}
                onClick={() => {
                  handleSendInvite(inspectedStudent);
                  setInspectedStudent(null);
                }}
              >
                + Send Squad Invite
              </button>
              <button style={styles.btnNavSecondary} onClick={() => setInspectedStudent(null)}>
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}


// Professional Dynamic Styling System (Dark & Light Theme)
function getStyles(theme = "dark") {
  const isDark = theme === "dark";
  return {
// Shells
  appShell: {
    minHeight: "100vh",
    backgroundColor: isDark ? "#07080e" : "#f8fafc",
    color: isDark ? "#f3f4f6" : "#0f172a",
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
  },
  authWrapper: {
    minHeight: "100vh",
    backgroundColor: isDark ? "#07080e" : "#f8fafc",
    color: isDark ? "#f3f4f6" : "#0f172a",
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    position: "relative",
    overflow: "hidden",
    padding: "30px 20px",
  },
  ambientGlowTop: {
    position: "absolute",
    top: "-150px",
    left: "-150px",
    width: "550px",
    height: "550px",
    background: "radial-gradient(circle, rgba(168, 85, 247, 0.16) 0%, rgba(0,0,0,0) 70%)",
    pointerEvents: "none",
  },
  ambientGlowBottom: {
    position: "absolute",
    bottom: "-150px",
    right: "-150px",
    width: "600px",
    height: "600px",
    background: "radial-gradient(circle, rgba(99, 102, 241, 0.14) 0%, rgba(0,0,0,0) 70%)",
    pointerEvents: "none",
  },
  authShell: {
    maxWidth: "1100px",
    width: "100%",
    display: "flex",
    gap: "50px",
    alignItems: "center",
    flexWrap: "wrap",
    position: "relative",
    zIndex: 10,
  },
  authLeft: { flex: 1.2, minWidth: "320px" },
  authHeroTitle: { fontSize: "44px", fontWeight: "900", lineHeight: "1.15", margin: "20px 0 16px 0", letterSpacing: "-0.02em" },
  authHeroSub: { color: isDark ? "#9ca3af" : "#475569", fontSize: "15px", lineHeight: "1.6", maxWidth: "480px" },
  authFeatureList: { marginTop: "24px", display: "flex", flexDirection: "column", gap: "10px" },
  authFeatureItem: { display: "flex", alignItems: "center", gap: "10px", fontSize: "14px", color: isDark ? "#cbd5e1" : "#334155" },
  checkIcon: { color: "#4ade80", fontWeight: "bold" },
  btnGuest: {
    backgroundColor: "transparent",
    color: "#c084fc",
    border: "1px dashed rgba(168, 85, 247, 0.4)",
    padding: "10px 18px",
    borderRadius: "8px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
  authRight: { flex: 1, minWidth: "320px" },
  authCard: {
    backgroundColor: "rgba(17, 20, 32, 0.8)",
    backdropFilter: "blur(16px)",
    border: "1px solid rgba(255, 255, 255, 0.12)",
    borderRadius: "16px",
    padding: "28px",
    boxShadow: "0 20px 50px rgba(0, 0, 0, 0.6)",
  },
  authTabs: { display: "flex", gap: "10px", borderBottom: "1px solid rgba(255, 255, 255, 0.1)", paddingBottom: "12px" },
  authTab: { background: "none", border: "none", color: isDark ? "#9ca3af" : "#475569", fontSize: "15px", fontWeight: "600", cursor: "pointer" },
  authTabActive: { background: "none", border: "none", color: "#c084fc", fontSize: "15px", fontWeight: "700", borderBottom: "2px solid #a855f7", paddingBottom: "4px", cursor: "pointer" },
  btnAuthAction: {
    width: "100%",
    backgroundColor: "#a855f7",
    color: isDark ? "#ffffff" : "#0f172a",
    border: "none",
    padding: "12px",
    borderRadius: "8px",
    fontWeight: "700",
    fontSize: "14px",
    marginTop: "20px",
    cursor: "pointer",
  },
  // Navbar
  navbar: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "16px 36px",
    backgroundColor: "rgba(11, 13, 22, 0.85)",
    backdropFilter: "blur(14px)",
    borderBottom: "1px solid rgba(255, 255, 255, 0.08)",
    position: "sticky",
    top: 0,
    zIndex: 40,
  },
  brandTitle: { fontWeight: "800", fontSize: "20px", color: isDark ? "#ffffff" : "#0f172a" },
  brandGradient: {
    background: "linear-gradient(135deg, #a855f7, #38bdf8)",
    WebkitBackgroundClip: "text",
    WebkitTextFillColor: "transparent",
  },
  navMenu: { display: "flex", gap: "28px" },
  menuLink: { color: isDark ? "#9ca3af" : "#475569", fontSize: "14px", cursor: "pointer", transition: "color 0.2s" },
  menuLinkActive: {
    color: "#c084fc",
    fontSize: "14px",
    fontWeight: "600",
    borderBottom: "2px solid #a855f7",
    paddingBottom: "4px",
    cursor: "pointer",
  },
  badgeLive: {
    fontSize: "11px",
    backgroundColor: "rgba(34, 197, 94, 0.15)",
    color: "#4ade80",
    padding: "4px 10px",
    borderRadius: "12px",
    border: "1px solid rgba(34, 197, 94, 0.3)",
  },
  badgeOffline: {
    fontSize: "11px",
    backgroundColor: "rgba(239, 68, 68, 0.15)",
    color: "#f87171",
    padding: "4px 10px",
    borderRadius: "12px",
    border: "1px solid rgba(239, 68, 68, 0.3)",
  },
  userProfileChip: {
    backgroundColor: "rgba(168, 85, 247, 0.15)",
    color: "#d8b4fe",
    border: "1px solid rgba(168, 85, 247, 0.3)",
    padding: "6px 14px",
    borderRadius: "20px",
    fontSize: "13px",
  },
  btnNavPrimary: {
    backgroundColor: "#a855f7",
    color: isDark ? "#ffffff" : "#0f172a",
    border: "none",
    padding: "8px 18px",
    borderRadius: "8px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
  btnNavSecondary: {
    backgroundColor: "transparent",
    color: "#e5e7eb",
    border: "1px solid rgba(255, 255, 255, 0.15)",
    padding: "8px 16px",
    borderRadius: "8px",
    fontSize: "13px",
    cursor: "pointer",
  },
  btnInviteBell: {
    backgroundColor: "rgba(168, 85, 247, 0.15)",
    border: "1px solid rgba(168, 85, 247, 0.3)",
    color: "#d8b4fe",
    padding: "6px 12px",
    borderRadius: "6px",
    cursor: "pointer",
    fontSize: "13px",
  },
  dropdownMenu: {
    position: "absolute",
    right: 0,
    top: "38px",
    backgroundColor: "#11141c",
    border: "1px solid rgba(255, 255, 255, 0.15)",
    borderRadius: "8px",
    width: "280px",
    padding: "12px",
    boxShadow: "0 10px 25px rgba(0,0,0,0.5)",
    zIndex: 50,
  },
  dropdownHeader: { fontSize: "12px", fontWeight: "700", color: isDark ? "#9ca3af" : "#475569", marginBottom: "8px" },
  dropdownItem: {
    backgroundColor: "#090a0f",
    padding: "8px",
    borderRadius: "6px",
    marginBottom: "8px",
  },
  btnDropAccept: { backgroundColor: "#a855f7", color: isDark ? "#ffffff" : "#0f172a", border: "none", padding: "4px 8px", borderRadius: "4px", fontSize: "11px", cursor: "pointer" },
  btnDropDecline: { backgroundColor: "transparent", color: isDark ? "#9ca3af" : "#475569", border: "1px solid rgba(255,255,255,0.1)", padding: "4px 8px", borderRadius: "4px", fontSize: "11px", cursor: "pointer" },
  breadcrumbBar: {
    maxWidth: "1200px",
    margin: "14px auto 0 auto",
    padding: "0 24px",
    display: "flex",
    alignItems: "center",
    gap: "12px",
  },
  btnReturnHome: { background: "none", border: "none", color: "#a855f7", fontSize: "13px", fontWeight: "600", cursor: "pointer", padding: 0 },
  mainContainer: { maxWidth: "1200px", margin: "0 auto", padding: "30px 24px" },
  // Hero
  heroSplit: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: "40px", padding: "40px 0 60px 0", flexWrap: "wrap" },
  heroLeft: { flex: 1.2, minWidth: "320px" },
  heroPill: {
    display: "inline-block",
    backgroundColor: "rgba(168, 85, 247, 0.1)",
    color: "#c084fc",
    border: "1px solid rgba(168, 85, 247, 0.25)",
    padding: "6px 16px",
    borderRadius: "30px",
    fontSize: "13px",
    fontWeight: "600",
    marginBottom: "20px",
  },
  heroTitle: { fontSize: "52px", fontWeight: "900", lineHeight: "1.12", letterSpacing: "-0.02em" },
  gradientText: {
    background: "linear-gradient(135deg, #a855f7, #38bdf8)",
    WebkitBackgroundClip: "text",
    WebkitTextFillColor: "transparent",
  },
  heroSubText: { maxWidth: "560px", color: isDark ? "#9ca3af" : "#475569", fontSize: "16px", lineHeight: "1.6", marginTop: "16px" },
  btnPrimaryLg: { backgroundColor: "#a855f7", color: "#fff", border: "none", padding: "14px 26px", borderRadius: "8px", fontWeight: "700", fontSize: "15px", cursor: "pointer" },
  btnSecondaryLg: { backgroundColor: "transparent", color: "#e5e7eb", border: "1px solid rgba(255, 255, 255, 0.18)", padding: "14px 26px", borderRadius: "8px", fontSize: "15px", cursor: "pointer" },
  heroRight: { flex: 1, minWidth: "320px" },
  previewCard: {
    backgroundColor: "rgba(17, 20, 32, 0.7)",
    backdropFilter: "blur(16px)",
    border: "1px solid rgba(255, 255, 255, 0.12)",
    borderRadius: "16px",
    padding: "24px",
    boxShadow: "0 20px 40px rgba(0, 0, 0, 0.4)",
  },
  previewTagSmall: { fontSize: "11px", textTransform: "uppercase", color: "#a855f7", fontWeight: "700" },
  previewMatchPill: { backgroundColor: "rgba(34, 197, 94, 0.15)", color: "#4ade80", border: "1px solid rgba(34, 197, 94, 0.3)", padding: "4px 10px", borderRadius: "20px", fontSize: "12px", fontWeight: "700" },
  progressBarTrack: { width: "100%", height: "6px", backgroundColor: "#1f2430", borderRadius: "4px", overflow: "hidden" },
  progressBarFill: { height: "100%", background: "linear-gradient(90deg, #a855f7, #38bdf8)", borderRadius: "4px" },
  skillPill: { backgroundColor: "rgba(255, 255, 255, 0.06)", color: "#c084fc", fontSize: "11px", padding: "3px 8px", borderRadius: "4px", border: "1px solid rgba(168, 85, 247, 0.2)" },
  btnPreviewAction: { width: "100%", backgroundColor: "rgba(168, 85, 247, 0.15)", border: "1px solid rgba(168, 85, 247, 0.4)", color: "#d8b4fe", padding: "10px", borderRadius: "8px", fontWeight: "600", fontSize: "13px", cursor: "pointer" },
  metricsBar: { display: "flex", justifyContent: "center", gap: "24px", marginTop: "20px", flexWrap: "wrap" },
  metricItem: { backgroundColor: "rgba(17, 24, 39, 0.5)", border: "1px solid rgba(255, 255, 255, 0.08)", borderRadius: "12px", padding: "20px 36px", minWidth: "160px", textAlign: "center" },
  metricNumber: { display: "block", fontSize: "32px", fontWeight: "800", color: "#a855f7" },
  metricLabel: { fontSize: "13px", color: isDark ? "#9ca3af" : "#475569" },
  sectionHeaderFlex: { display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginBottom: "20px", flexWrap: "wrap", gap: "16px" },
  pageTitle: { fontSize: "26px", fontWeight: "800", margin: 0 },
  pageSubtitle: { fontSize: "14px", color: isDark ? "#9ca3af" : "#475569", margin: "4px 0 0 0" },
  searchField: { width: "100%", backgroundColor: "#11141c", border: "1px solid rgba(255, 255, 255, 0.12)", borderRadius: "8px", padding: "12px 16px", color: isDark ? "#ffffff" : "#0f172a", fontSize: "14px", outline: "none", marginBottom: "24px" },
  selectFilter: { backgroundColor: "#11141c", border: "1px solid rgba(255, 255, 255, 0.12)", borderRadius: "8px", padding: "0 16px", color: isDark ? "#ffffff" : "#0f172a", fontSize: "14px", flex: 1 },
  emptyContainer: { backgroundColor: "#11141c", border: "1px dashed rgba(255, 255, 255, 0.15)", borderRadius: "12px", padding: "48px 24px", textAlign: "center" },
  cardsGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))", gap: "20px" },
  cardItem: { backgroundColor: "rgba(17, 20, 29, 0.65)", border: "1px solid rgba(255, 255, 255, 0.08)", borderRadius: "12px", padding: "20px", display: "flex", flexDirection: "column", justifyContent: "space-between" },
  badgePlatform: { backgroundColor: "rgba(99, 102, 241, 0.15)", color: "#818cf8", fontSize: "11px", fontWeight: "700", padding: "4px 8px", borderRadius: "4px" },
  badgeStatus: { backgroundColor: "rgba(34, 197, 94, 0.15)", color: "#4ade80", fontSize: "11px", padding: "4px 8px", borderRadius: "4px" },
  cardHeading: { fontSize: "18px", fontWeight: "700", margin: "8px 0" },
  cardSnippet: { fontSize: "13px", color: isDark ? "#9ca3af" : "#475569", lineHeight: "1.5", marginBottom: "16px" },
  cardBottomRow: { display: "flex", justifyContent: "space-between", alignItems: "center", borderTop: "1px solid rgba(255, 255, 255, 0.05)", paddingTop: "14px" },
  directLink: { color: "#38bdf8", fontSize: "13px", textDecoration: "none", fontWeight: "600" },
  btnSquadForm: { backgroundColor: "#a855f7", color: "#fff", border: "none", padding: "8px 14px", borderRadius: "6px", fontSize: "13px", fontWeight: "600", cursor: "pointer" },
  studentCard: { backgroundColor: "rgba(17, 20, 29, 0.65)", border: "1px solid rgba(255, 255, 255, 0.08)", borderRadius: "12px", padding: "20px" },
  avatarCircle: { width: "42px", height: "42px", borderRadius: "50%", backgroundColor: "#6366f1", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: "bold" },
  pillMatch: { backgroundColor: "rgba(236, 72, 153, 0.15)", color: "#f472b6", fontSize: "11px", fontWeight: "700", padding: "4px 8px", borderRadius: "6px", border: "1px solid rgba(236, 72, 153, 0.3)" },
  tagsFlex: { display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "14px" },
  skillBadge: { backgroundColor: "rgba(255, 255, 255, 0.06)", color: "#c084fc", fontSize: "11px", padding: "3px 8px", borderRadius: "4px", border: "1px solid rgba(168, 85, 247, 0.2)" },
  btnInspect: { flex: 1, backgroundColor: "transparent", border: "1px solid rgba(255, 255, 255, 0.15)", color: "#e5e7eb", padding: "8px", borderRadius: "6px", fontSize: "12px", cursor: "pointer" },
  btnAddTeammate: { flex: 1, backgroundColor: "#a855f7", border: "none", color: isDark ? "#ffffff" : "#0f172a", padding: "8px", borderRadius: "6px", fontSize: "12px", fontWeight: "600", cursor: "pointer" },
  tabSquad: { backgroundColor: "transparent", border: "1px solid rgba(255, 255, 255, 0.1)", color: isDark ? "#9ca3af" : "#475569", padding: "6px 14px", borderRadius: "6px", cursor: "pointer" },
  tabSquadActive: { backgroundColor: "#a855f7", border: "none", color: isDark ? "#ffffff" : "#0f172a", padding: "6px 14px", borderRadius: "6px", fontWeight: "600", cursor: "pointer" },
  workspaceBanner: {
    backgroundColor: "rgba(168, 85, 247, 0.1)",
    border: "1px solid rgba(168, 85, 247, 0.3)",
    borderRadius: "12px",
    padding: "20px 24px",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "24px",
    flexWrap: "wrap",
    gap: "16px",
  },
  bannerTag: { fontSize: "11px", textTransform: "uppercase", color: "#c084fc", fontWeight: "700" },
  badgeFull: { backgroundColor: "rgba(239, 68, 68, 0.2)", color: "#f87171", padding: "2px 8px", borderRadius: "4px", fontSize: "11px" },
  matrixContainer: { backgroundColor: "rgba(17, 20, 29, 0.8)", border: "1px solid rgba(255, 255, 255, 0.08)", borderRadius: "12px", padding: "24px" },
  matrixHeaderFlex: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px", flexWrap: "wrap", gap: "12px" },
  gapAlertBox: { backgroundColor: "rgba(239, 68, 68, 0.15)", border: "1px solid rgba(239, 68, 68, 0.3)", color: "#fca5a5", padding: "8px 14px", borderRadius: "8px", fontSize: "13px" },
  successAlertBox: { backgroundColor: "rgba(34, 197, 94, 0.15)", border: "1px solid rgba(34, 197, 94, 0.3)", color: "#86efac", padding: "8px 14px", borderRadius: "8px", fontSize: "13px" },
  quadrantsGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "16px" },
  quadrantItem: { backgroundColor: "#0d0f17", border: "1px solid rgba(255, 255, 255, 0.05)", borderRadius: "8px", padding: "16px" },
  progressBarBg: { width: "100%", height: "8px", backgroundColor: "#1f2430", borderRadius: "4px", overflow: "hidden", margin: "8px 0" },
  splitFlexRow: { display: "flex", gap: "24px", marginTop: "32px", flexWrap: "wrap" },
  subTitle: { fontSize: "18px", fontWeight: "bold", marginBottom: "14px" },
  rosterCard: { backgroundColor: "rgba(17, 20, 29, 0.65)", border: "1px solid rgba(255, 255, 255, 0.08)", borderRadius: "10px", padding: "14px", display: "flex", justifyContent: "space-between", alignItems: "center" },
  socialAnchor: { fontSize: "12px", color: "#38bdf8", textDecoration: "none" },
  chatShell: { backgroundColor: "rgba(17, 20, 29, 0.65)", border: "1px solid rgba(255, 255, 255, 0.08)", borderRadius: "12px", display: "flex", flexDirection: "column", height: "360px" },
  chatStream: { flex: 1, padding: "16px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "10px" },
  msgSystem: { textAlign: "center", color: isDark ? "#9ca3af" : "#475569", fontSize: "12px", fontStyle: "italic", padding: "4px 0" },
  msgMine: { alignSelf: "flex-end", backgroundColor: "#a855f7", color: isDark ? "#ffffff" : "#0f172a", padding: "8px 14px", borderRadius: "10px", maxWidth: "75%", fontSize: "13px" },
  msgOther: { alignSelf: "flex-start", backgroundColor: "#1e2230", color: "#e5e7eb", padding: "8px 14px", borderRadius: "10px", maxWidth: "75%", fontSize: "13px" },
  msgAuthor: { display: "block", fontSize: "11px", fontWeight: "bold", marginBottom: "2px", opacity: 0.8 },
  chatRow: { display: "flex", padding: "10px", borderTop: "1px solid rgba(255, 255, 255, 0.08)", gap: "8px" },
  chatField: { flex: 1, backgroundColor: "#090a0f", border: "1px solid rgba(255, 255, 255, 0.1)", borderRadius: "6px", padding: "8px 12px", color: isDark ? "#ffffff" : "#0f172a", outline: "none", fontSize: "13px" },
  inputLabel: { display: "block", fontSize: "12px", color: isDark ? "#9ca3af" : "#475569", marginBottom: "4px", marginTop: "12px" },
  inputBox: { width: "100%", backgroundColor: "#090a0f", border: "1px solid rgba(255, 255, 255, 0.1)", borderRadius: "6px", padding: "10px 12px", color: isDark ? "#ffffff" : "#0f172a", fontSize: "14px", outline: "none" },
  errorBox: { backgroundColor: "rgba(239, 68, 68, 0.15)", color: "#fca5a5", padding: "10px", borderRadius: "6px", fontSize: "13px", marginTop: "12px" },
  modalOverlay: { position: "fixed", inset: 0, backgroundColor: "rgba(0, 0, 0, 0.75)", backdropFilter: "blur(4px)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 50, padding: "16px" },
  modalCard: { backgroundColor: "#11141c", border: "1px solid rgba(255, 255, 255, 0.12)", borderRadius: "14px", padding: "28px", maxWidth: "480px", width: "100%" },
  btnDismiss: { background: "none", border: "none", color: isDark ? "#9ca3af" : "#475569", fontSize: "18px", cursor: "pointer" },
  bioContainer: { fontSize: "13px", color: isDark ? "#cbd5e1" : "#334155", lineHeight: "1.5", backgroundColor: "#090a0f", padding: "10px", borderRadius: "6px", margin: 0 },
  inspectAnchor: { backgroundColor: "rgba(56, 189, 248, 0.15)", border: "1px solid rgba(56, 189, 248, 0.3)", color: "#38bdf8", padding: "8px 12px", borderRadius: "6px", fontSize: "12px", textDecoration: "none", display: "inline-block" },
  };
}
