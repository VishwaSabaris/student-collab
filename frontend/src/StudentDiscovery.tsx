import { useEffect, useState } from "react";
import "./StudentDiscovery.css";

interface Skill {
  name: string;
  category: string;
  proficiency: string;
}

interface Project {
  id: string;
  title: string;
  description: string;
  technologies: string;
  github_url: string | null;
  live_url: string | null;
}

interface LearningInterest {
  topic: string;
  status: string;
}

interface Student {
  user_id: string;
  full_name: string;
  college: string | null;
  department: string | null;
  year_of_study: number | null;
  bio: string | null;
  github_url: string | null;
  linkedin_url: string | null;
  skills: Skill[];
  projects: Project[];
  learning_interests: LearningInterest[];
}

interface StudentResponse {
  items: Student[];
  total: number;
  limit: number;
  offset: number;
}

const PAGE_SIZE = 9;

export default function StudentDiscovery() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState("");

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [skill, setSkill] = useState("");
  const [topic, setTopic] = useState("");
  const [page, setPage] = useState(0);

  const [data, setData] = useState<StudentResponse>({
    items: [],
    total: 0,
    limit: PAGE_SIZE,
    offset: 0,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [authenticated, setAuthenticated] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(0);
    }, 300);

    return () => window.clearTimeout(timer);
  }, [searchInput]);

  async function login(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthLoading(true);
    setAuthError("");

    try {
      const response = await fetch("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof result.detail === "string"
            ? result.detail
            : `Sign-in failed (HTTP ${response.status}).`,
        );
      }

      if (typeof result.access_token !== "string") {
        throw new Error("The server did not return an access token.");
      }

      setToken(result.access_token);
      setAuthenticated(true);
      setPassword("");
    } catch (err) {
      setAuthError(
        err instanceof Error ? err.message : "Unable to sign in.",
      );
    } finally {
      setAuthLoading(false);
    }
  }

  useEffect(() => {
    if (!authenticated || !token) return;

    const controller = new AbortController();

    async function loadStudents() {
      setLoading(true);
      setError("");

      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(page * PAGE_SIZE),
      });

      if (search) params.set("q", search);
      if (skill.trim()) params.set("skill", skill.trim());
      if (topic.trim()) params.set("topic", topic.trim());

      try {
        const response = await fetch(
          `/api/v1/students?${params.toString()}`,
          {
            signal: controller.signal,
            headers: {
              Accept: "application/json",
              Authorization: `Bearer ${token}`,
            },
          },
        );

        if (response.status === 401) {
          setAuthenticated(false);
          setToken("");
          throw new Error("Your session expired. Please sign in again.");
        }

        if (!response.ok) {
          throw new Error(`The server returned HTTP ${response.status}.`);
        }

        const result: StudentResponse = await response.json();

        if (
          !Array.isArray(result.items) ||
          typeof result.total !== "number"
        ) {
          throw new Error("The API returned an unexpected response.");
        }

        setData(result);
      } catch (err) {
        if (err instanceof Error && err.name === "AbortError") return;

        setError(
          err instanceof Error ? err.message : "Unable to load students.",
        );
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void loadStudents();
    return () => controller.abort();
  }, [authenticated, token, search, skill, topic, page]);

  function signOut() {
    setToken("");
    setAuthenticated(false);
    setPassword("");
    setData({ items: [], total: 0, limit: PAGE_SIZE, offset: 0 });
    setPage(0);
  }

  const totalPages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));

  return (
    <section className="students-section" id="students">
      <div className="section-kicker">YOUR COLLABORATION NETWORK</div>
      <div className="students-heading">
        <div>
          <h2>Find your <span>people.</span></h2>
          <p className="students-subtitle">
            Discover students, explore their skills, and find people
            learning the same things you are.
          </p>
        </div>
        {authenticated && (
          <button className="student-secondary-button" onClick={signOut}>
            Sign out
          </button>
        )}
      </div>

      {!authenticated ? (
        <form className="student-login" onSubmit={login}>
          <div className="login-symbol">✳</div>
          <h3>Sign in to discover students</h3>
          <p>Use your Student Collab account to continue.</p>

          <label>
            Email address
            <input
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>

          <label>
            Password
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>

          {authError && <p className="student-error" role="alert">{authError}</p>}

          <button className="student-primary-button" disabled={authLoading}>
            {authLoading ? "Signing in…" : "Sign in"}
          </button>
          <p className="login-note">
            Your access token is kept in memory for this page session.
          </p>
        </form>
      ) : (
        <>
          <div className="student-filters">
            <label>
              <span>SEARCH STUDENTS</span>
              <input
                type="search"
                placeholder="Name, college, or department"
                value={searchInput}
                onChange={(event) => {
                  setSearchInput(event.target.value);
                  setPage(0);
                }}
              />
            </label>
            <label>
              <span>SKILL</span>
              <input
                placeholder="e.g. Python, React, AWS"
                value={skill}
                onChange={(event) => {
                  setSkill(event.target.value);
                  setPage(0);
                }}
              />
            </label>
            <label>
              <span>LEARNING TOPIC</span>
              <input
                placeholder="e.g. AI, cloud, design"
                value={topic}
                onChange={(event) => {
                  setTopic(event.target.value);
                  setPage(0);
                }}
              />
            </label>
            <button
              className="student-secondary-button"
              onClick={() => {
                setSearchInput("");
                setSearch("");
                setSkill("");
                setTopic("");
                setPage(0);
              }}
            >
              Clear filters
            </button>
          </div>

          <div className="student-result-count">
            {data.total} {data.total === 1 ? "student" : "students"} found
          </div>

          {loading && (
            <div className="student-status" role="status">
              <span className="student-spinner" />
              Discovering students…
            </div>
          )}

          {!loading && error && (
            <div className="student-status student-status-error" role="alert">
              <strong>Couldn't load students</strong>
              <p>{error}</p>
              <button
                className="student-secondary-button"
                onClick={() => setPage((current) => current)}
              >
                Retry
              </button>
            </div>
          )}

          {!loading && !error && data.items.length === 0 && (
            <div className="student-empty">
              <div className="login-symbol">⌕</div>
              <h3>No students found</h3>
              <p>
                Try different filters, or come back when more students
                have completed their profiles.
              </p>
            </div>
          )}

          {!loading && !error && data.items.length > 0 && (
            <>
              <div className="student-grid">
                {data.items.map((student) => (
                  <article className="student-card" key={student.user_id}>
                    <div className="student-card-top">
                      <div className="student-avatar" aria-hidden="true">
                        {student.full_name.trim().charAt(0).toUpperCase() || "S"}
                      </div>
                      <div className="student-card-identity">
                        <h3>{student.full_name}</h3>
                        <p>
                          {[student.department, student.college]
                            .filter(Boolean)
                            .join(" · ") || "Student Collab member"}
                        </p>
                        {student.year_of_study && (
                          <span className="student-year">
                            Year {student.year_of_study}
                          </span>
                        )}
                      </div>
                    </div>

                    {student.bio && <p className="student-bio">{student.bio}</p>}

                    <div className="student-detail-block">
                      <span className="student-label">SKILLS</span>
                      {student.skills.length ? (
                        <div className="student-tags">
                          {student.skills.map((item, index) => (
                            <span
                              className="student-tag"
                              key={`${item.name}-${index}`}
                              title={`${item.category} · ${item.proficiency}`}
                            >
                              {item.name}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="student-muted">No skills listed yet.</p>
                      )}
                    </div>

                    <div className="student-detail-block">
                      <span className="student-label">LEARNING</span>
                      {student.learning_interests.length ? (
                        <div className="student-tags">
                          {student.learning_interests.map((item, index) => (
                            <span
                              className="student-tag student-tag-learning"
                              key={`${item.topic}-${index}`}
                            >
                              {item.topic}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="student-muted">No learning topics listed.</p>
                      )}
                    </div>

                    {student.projects.length > 0 && (
                      <div className="student-detail-block">
                        <span className="student-label">
                          PROJECTS · {student.projects.length}
                        </span>
                        <div className="student-project-list">
                          {student.projects.slice(0, 2).map((project) => (
                            <div key={project.id} className="student-project">
                              <strong>{project.title}</strong>
                              {project.description && (
                                <p>{project.description}</p>
                              )}
                              {project.technologies && (
                                <span>{project.technologies}</span>
                              )}
                              <div className="student-project-links">
                                {project.github_url && (
                                  <a href={project.github_url} target="_blank" rel="noreferrer">
                                    GitHub ↗
                                  </a>
                                )}
                                {project.live_url && (
                                  <a href={project.live_url} target="_blank" rel="noreferrer">
                                    Live demo ↗
                                  </a>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="student-card-footer">
                      {student.github_url && (
                        <a href={student.github_url} target="_blank" rel="noreferrer">
                          GitHub ↗
                        </a>
                      )}
                      {student.linkedin_url && (
                        <a href={student.linkedin_url} target="_blank" rel="noreferrer">
                          LinkedIn ↗
                        </a>
                      )}
                    </div>
                  </article>
                ))}
              </div>

              <div className="student-pagination">
                <span>
                  Showing {data.offset + 1}–
                  {Math.min(data.offset + data.items.length, data.total)} of {data.total}
                </span>
                <div>
                  <button
                    className="student-secondary-button"
                    disabled={page === 0}
                    onClick={() => setPage((current) => current - 1)}
                  >
                    ← Previous
                  </button>
                  <span>{page + 1} / {totalPages}</span>
                  <button
                    className="student-secondary-button"
                    disabled={page + 1 >= totalPages}
                    onClick={() => setPage((current) => current + 1)}
                  >
                    Next →
                  </button>
                </div>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
