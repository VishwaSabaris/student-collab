import { useEffect, useState } from "react";
import "./App.css";
import StudentDiscovery from "./StudentDiscovery";

type Platform = "devpost" | "unstop" | "other" | "manual";
type Mode = "online" | "offline" | "hybrid" | "unknown";

interface Hackathon {
  id: string;
  title: string;
  description: string | null;
  platform: Platform;
  source_url: string | null;
  application_url: string;
  registration_deadline: string | null;
  event_start: string | null;
  event_end: string | null;
  mode: Mode;
  status: string;
}

interface HackathonListResponse {
  items: Hackathon[];
  total: number;
  limit: number;
  offset: number;
}

const PAGE_SIZE = 9;

function formatDate(value: string | null): string {
  if (!value) return "Not announced";

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date unavailable";

  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(date);
}

type DeadlineStatus =
  | "closed"
  | "today"
  | "soon"
  | "open"
  | "unknown";

function getDeadlineStatus(value: string | null): DeadlineStatus {
  if (!value) return "unknown";

  const deadline = new Date(value);
  const now = new Date();

  if (Number.isNaN(deadline.getTime())) return "unknown";
  if (deadline.getTime() <= now.getTime()) return "closed";

  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const deadlineDay = new Date(
    deadline.getFullYear(),
    deadline.getMonth(),
    deadline.getDate(),
  );

  if (deadlineDay.getTime() === today.getTime()) return "today";

  const daysRemaining = Math.ceil(
    (deadline.getTime() - now.getTime()) / (24 * 60 * 60 * 1000),
  );

  if (daysRemaining <= 3) return "soon";
  return "open";
}

const DEADLINE_LABELS: Record<DeadlineStatus, string> = {
  closed: "Registration closed",
  today: "Closing today",
  soon: "Closing soon",
  open: "Open for registration",
  unknown: "Deadline not announced",
};

function platformLabel(platform: Platform): string {
  const labels: Record<Platform, string> = {
    devpost: "Devpost",
    unstop: "Unstop",
    other: "Other platform",
    manual: "Student Collab",
  };

  return labels[platform] ?? platform;
}

function modeLabel(mode: Mode): string {
  const labels: Record<Mode, string> = {
    online: "Online",
    offline: "In person",
    hybrid: "Hybrid",
    unknown: "Mode TBA",
  };

  return labels[mode] ?? mode;
}

function App() {
  const [activeView, setActiveView] = useState<"hackathons" | "students">("hackathons");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [platform, setPlatform] = useState("");
  const [mode, setMode] = useState("");
  const [openOnly, setOpenOnly] = useState(false);
  const [sortBy, setSortBy] = useState("deadline");
  const [sortOrder, setSortOrder] = useState("asc");
  const [page, setPage] = useState(0);

  const [data, setData] = useState<HackathonListResponse>({
    items: [],
    total: 0,
    limit: PAGE_SIZE,
    offset: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(0);
    }, 300);

    return () => window.clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    const controller = new AbortController();

    async function loadHackathons() {
      setLoading(true);
      setError("");

      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(page * PAGE_SIZE),
        sort_by: sortBy,
        sort_order: sortOrder,
      });

      if (search) params.set("search", search);
      if (platform) params.set("platform", platform);
      if (mode) params.set("mode", mode);
      if (openOnly) params.set("upcoming_only", "true");

      try {
        const response = await fetch(
          `/api/v1/hackathons?${params.toString()}`,
          {
            signal: controller.signal,
            headers: { Accept: "application/json" },
          },
        );

        if (!response.ok) {
          throw new Error(
            `The server returned HTTP ${response.status}.`,
          );
        }

        const result: HackathonListResponse = await response.json();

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
          err instanceof Error
            ? err.message
            : "Unable to load hackathons.",
        );
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void loadHackathons();

    return () => controller.abort();
  }, [search, platform, mode, openOnly, sortBy, sortOrder, page]);

  const totalPages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));

  function resetFilters() {
    setSearchInput("");
    setSearch("");
    setPlatform("");
    setMode("");
    setOpenOnly(false);
    setSortBy("deadline");
    setSortOrder("asc");
    setPage(0);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Student Collab home">
          <span className="brand-mark">S</span>
          <span>
            Student<span className="brand-accent">Collab</span>
          </span>
        </a>

        <nav className="top-nav" aria-label="Main navigation">
          <button
            type="button"
            className={activeView === "hackathons" ? "nav-view-button nav-active" : "nav-view-button"}
            onClick={() => setActiveView("hackathons")}
          >
            Hackathons
          </button>
          <button
            type="button"
            className={activeView === "students" ? "nav-view-button nav-active" : "nav-view-button"}
            onClick={() => setActiveView("students")}
          >
            Students
          </button>
          <a href="#how-it-works" onClick={() => setActiveView("hackathons")}>How it works</a>
        </nav>

        <a className="nav-cta" href="#hackathons">
          Explore events <span aria-hidden="true">↗</span>
        </a>
      </header>

      <main>
        {activeView === "hackathons" && (
          <>
        <section className="hero" id="hackathons">
          <div className="hero-content">
            <div className="eyebrow">
              <span className="eyebrow-dot" />
              YOUR NEXT BIG IDEA STARTS HERE
            </div>

            <h1>
              Find your next
              <br />
              <span className="gradient-text">hackathon.</span>
            </h1>

            <p className="hero-description">
              Discover opportunities, build with talented people, and
              turn your ideas into something real.
            </p>

            <a className="hero-button" href="#discover">
              Discover opportunities <span aria-hidden="true">↓</span>
            </a>

            <div className="hero-note">
              <span className="note-icon">✦</span>
              Opportunities for builders, creators and problem-solvers
            </div>
          </div>

          <div className="hero-art" aria-hidden="true">
            <div className="orbit orbit-one" />
            <div className="orbit orbit-two" />
            <div className="orbit orbit-three" />

            <div className="floating-card floating-card-top">
              <span className="float-icon purple">✳</span>
              <span>
                <strong>Build something</strong>
                <small>Beyond the classroom</small>
              </span>
            </div>

            <div className="hero-core">
              <div className="core-inner">
                <span className="core-spark">✳</span>
                <span className="core-label">IDEA</span>
                <span className="core-arrow">↗</span>
              </div>
            </div>

            <div className="floating-card floating-card-bottom">
              <span className="float-icon orange">⌘</span>
              <span>
                <strong>Meet your team</strong>
                <small>Learn by building</small>
              </span>
            </div>

            <span className="art-star star-one">✦</span>
            <span className="art-star star-two">✧</span>
            <span className="art-star star-three">✳</span>
          </div>
        </section>

        <section className="discover-section" id="discover">
          <div className="section-heading">
            <div>
              <div className="section-kicker">THE OPPORTUNITY BOARD</div>
              <h2>Explore hackathons<span>.</span></h2>
              <p className="section-subtitle">
                Find an event that matches your interests and ambitions.
              </p>
            </div>

            <div className="results-count">
              <span className="results-number">{data.total}</span>
              <span>published opportunities</span>
            </div>
          </div>

          <div className="filter-panel">
            <label className="search-box">
              <span className="search-icon" aria-hidden="true">⌕</span>
              <input
                type="search"
                placeholder="Search hackathons by name or description..."
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                aria-label="Search hackathons"
              />
              <kbd>SEARCH</kbd>
            </label>

            <div className="filter-row">
              <label className="filter-control">
                <span>PLATFORM</span>
                <select
                  value={platform}
                  onChange={(event) => {
                    setPlatform(event.target.value);
                    setPage(0);
                  }}
                >
                  <option value="">All platforms</option>
                  <option value="devpost">Devpost</option>
                  <option value="unstop">Unstop</option>
                  <option value="other">Other</option>
                  <option value="manual">Student Collab</option>
                </select>
              </label>

              <label className="filter-control">
                <span>FORMAT</span>
                <select
                  value={mode}
                  onChange={(event) => {
                    setMode(event.target.value);
                    setPage(0);
                  }}
                >
                  <option value="">All formats</option>
                  <option value="online">Online</option>
                  <option value="offline">In person</option>
                  <option value="hybrid">Hybrid</option>
                  <option value="unknown">To be announced</option>
                </select>
              </label>

              <label className="filter-control">
                <span>SORT BY</span>
                <select
                  value={sortBy}
                  onChange={(event) => {
                    setSortBy(event.target.value);
                    setPage(0);
                  }}
                >
                  <option value="deadline">Registration deadline</option>
                  <option value="title">Title</option>
                  <option value="created_at">Recently added</option>
                </select>
              </label>

              <label className="filter-control order-control">
                <span>ORDER</span>
                <select
                  value={sortOrder}
                  onChange={(event) => {
                    setSortOrder(event.target.value);
                    setPage(0);
                  }}
                >
                  <option value="asc">Ascending</option>
                  <option value="desc">Descending</option>
                </select>
              </label>

              <label className="open-only-control">
                <input
                  type="checkbox"
                  checked={openOnly}
                  onChange={(event) => {
                    setOpenOnly(event.target.checked);
                    setPage(0);
                  }}
                />
                <span>Open only</span>
              </label>

              <button className="reset-button" onClick={resetFilters}>
                Reset filters
              </button>
            </div>
          </div>

          {loading && (
            <div className="status-panel" role="status">
              <span className="spinner" />
              <span>Finding opportunities...</span>
            </div>
          )}

          {!loading && error && (
            <div className="status-panel error-panel" role="alert">
              <span className="status-symbol">!</span>
              <div>
                <strong>Couldn't load hackathons</strong>
                <p>{error}</p>
                <p>
                  Check that the FastAPI backend is running and the
                  frontend proxy is configured.
                </p>
                <button
                  className="retry-button"
                  onClick={() => setPage((current) => current)}
                >
                  Retry
                </button>
              </div>
            </div>
          )}

          {!loading && !error && data.items.length === 0 && (
            <div className="empty-state">
              <div className="empty-icon">⌕</div>
              <h3>No hackathons found yet</h3>
              <p>
                Try different search terms or clear your filters.
                Only published hackathons appear here.
              </p>
              <button className="secondary-button" onClick={resetFilters}>
                Clear filters
              </button>
            </div>
          )}

          {!loading && !error && data.items.length > 0 && (
            <>
              <div className="hackathon-grid">
                {data.items.map((hackathon, index) => (
                  <article className="hackathon-card" key={hackathon.id}>
                    <div className={`card-accent accent-${index % 4}`}>
                      <span className="card-category">
                        {platformLabel(hackathon.platform)}
                      </span>
                      <span className="card-symbol" aria-hidden="true">
                        {["✳", "⌘", "◇", "✦"][index % 4]}
                      </span>
                    </div>

                    <div className="card-body">
                      <div className="card-tags">
                        <span className="mode-tag">
                          <span className="mode-dot" />
                          {modeLabel(hackathon.mode)}
                        </span>
                        <span
                          className={`deadline-badge deadline-${getDeadlineStatus(
                            hackathon.registration_deadline,
                          )}`}
                        >
                          {DEADLINE_LABELS[
                            getDeadlineStatus(hackathon.registration_deadline)
                          ]}
                        </span>
                      </div>

                      <h3>{hackathon.title}</h3>

                      <p className="card-description">
                        {hackathon.description?.trim() ||
                          "Explore the event details and discover what you can build."}
                      </p>

                      <div className="card-dates">
                        <div className="date-row">
                          <span className="date-icon" aria-hidden="true">◷</span>
                          <span className="date-label">Registration deadline</span>
                          <strong>
                            {formatDate(hackathon.registration_deadline)}
                          </strong>
                        </div>
                        <div className="date-row">
                          <span className="date-icon" aria-hidden="true">▦</span>
                          <span className="date-label">Event starts</span>
                          <strong>{formatDate(hackathon.event_start)}</strong>
                        </div>
                        <div className="date-row">
                          <span className="date-icon" aria-hidden="true">◷</span>
                          <span className="date-label">Event ends</span>
                          <strong>{formatDate(hackathon.event_end)}</strong>
                        </div>
                      </div>

                      <div className="card-actions">
                        <a
                          className="apply-button"
                          href={hackathon.application_url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          View opportunity <span aria-hidden="true">↗</span>
                        </a>
                        {hackathon.source_url && (
                          <a
                            className="source-link"
                            href={hackathon.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            Original event ↗
                          </a>
                        )}
                      </div>
                    </div>
                  </article>
                ))}
              </div>

              <div className="pagination">
                <span className="pagination-info">
                  Showing {data.offset + 1}–
                  {Math.min(data.offset + data.items.length, data.total)} of{" "}
                  {data.total}
                </span>

                <div className="pagination-actions">
                  <button
                    className="page-button"
                    disabled={page === 0}
                    onClick={() => setPage((current) => current - 1)}
                  >
                    ← Previous
                  </button>
                  <span className="page-indicator">
                    {page + 1} / {totalPages}
                  </span>
                  <button
                    className="page-button"
                    disabled={page + 1 >= totalPages}
                    onClick={() => setPage((current) => current + 1)}
                  >
                    Next →
                  </button>
                </div>
              </div>
            </>
          )}
        </section>

        <section className="how-section" id="how-it-works">
          <div className="section-kicker">YOUR NEXT CHAPTER</div>
          <h2>From curious to <span>creator.</span></h2>
          <p>Three steps to turn an opportunity into an experience.</p>

          <div className="steps-grid">
            <div className="step-card">
              <span className="step-number">01</span>
              <div className="step-icon">⌕</div>
              <h3>Discover</h3>
              <p>Find opportunities that fit your interests and goals.</p>
            </div>
            <div className="step-card">
              <span className="step-number">02</span>
              <div className="step-icon">⌘</div>
              <h3>Collaborate</h3>
              <p>Bring your skills and ideas to a team that builds together.</p>
            </div>
            <div className="step-card">
              <span className="step-number">03</span>
              <div className="step-icon">↗</div>
              <h3>Create</h3>
              <p>Learn by doing and turn your ideas into real projects.</p>
            </div>
          </div>
        </section>
          </>
        )}
        {activeView === "students" && <StudentDiscovery />}
      </main>

      <footer className="footer">
        <a className="brand footer-brand" href="/">
          <span className="brand-mark">S</span>
          <span>
            Student<span className="brand-accent">Collab</span>
          </span>
        </a>
        <span>Built for students who build things.</span>
        <a href="#hackathons">Back to top ↑</a>
      </footer>
    </div>
  );
}

export default App;
