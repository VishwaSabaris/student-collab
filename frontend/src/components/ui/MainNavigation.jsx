import React, { useEffect, useRef } from "react";
import {
  Bell,
  BriefcaseBusiness,
  ChevronDown,
  Home,
  LogOut,
  MessageSquareText,
  Moon,
  Search,
  ShieldCheck,
  Sun,
  UserRound,
  Users,
  UsersRound,
} from "lucide-react";
import DropdownMenu from "./DropdownMenu";
import { Avatar } from "./SharedUI";

export default function MainNavigation({
  activeTab,
  onSelectTab,
  currentUser,
  theme,
  onToggleTheme,
  unreadNotifications = 0,
  pendingInvites = 0,
  globalSearch,
  onGlobalSearchChange,
  onGlobalSearchSubmit,
  onLogout,
}) {
  const searchInputRef = useRef(null);

  useEffect(() => {
    const handleGlobalShortcut = (e) => {
      if (e.key !== "/" || e.metaKey || e.ctrlKey || e.altKey) return;
      const tag = document.activeElement?.tagName?.toLowerCase();
      if (
        tag === "input" ||
        tag === "textarea" ||
        tag === "select" ||
        document.activeElement?.isContentEditable
      ) {
        return;
      }
      e.preventDefault();
      searchInputRef.current?.focus();
    };
    document.addEventListener("keydown", handleGlobalShortcut);
    return () => document.removeEventListener("keydown", handleGlobalShortcut);
  }, []);

  const navItems = [
    { id: "home", label: "Home", icon: Home },
    { id: "teammates", label: "My Network", icon: Users, badge: pendingInvites },
    { id: "hackathons", label: "Hackathons", icon: BriefcaseBusiness },
    { id: "workspace", label: "Teams", icon: UsersRound },
    { id: "community", label: "Community", icon: MessageSquareText },
    { id: "notifications", label: "Notifications", icon: Bell, badge: unreadNotifications },
  ];

  return (
    <>
      <a href="#main-content" className="hm-skip-link">
        Skip to main content
      </a>

      <header className="hm-navbar">
        <div className="hm-navbar-inner">
          <div className="hm-nav-left">
            <button
              type="button"
              onClick={() => onSelectTab("home")}
              aria-label="HackMate Home"
              style={{
                display: "flex",
                alignItems: "center",
                gap: "8px",
                background: "none",
                border: "none",
                padding: 0,
                cursor: "pointer",
              }}
            >
              <svg width="34" height="34" viewBox="0 0 48 48" fill="none" aria-hidden="true">
                <rect width="48" height="48" rx="8" fill="var(--hm-primary)" />
                <path
                  d="M15 14V34M33 14V34M15 24H33"
                  stroke="#FFFFFF"
                  strokeWidth="4.5"
                  strokeLinecap="round"
                />
              </svg>
            </button>

            <form
              className="hm-search-box"
              onSubmit={(e) => {
                e.preventDefault();
                if (onGlobalSearchSubmit) onGlobalSearchSubmit();
              }}
            >
              <Search size={16} strokeWidth={1.75} />
              <input
                ref={searchInputRef}
                type="search"
                className="hm-search-input"
                placeholder="Search (press /)"
                value={globalSearch}
                onChange={(e) => onGlobalSearchChange(e.target.value)}
                aria-label="Global search"
              />
            </form>
          </div>

          <nav className="hm-nav-items" aria-label="Primary navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  type="button"
                  className={`hm-nav-item ${activeTab === item.id ? "active" : ""}`}
                  aria-current={activeTab === item.id ? "page" : undefined}
                  onClick={() => onSelectTab(item.id)}
                >
                  <Icon size={20} strokeWidth={1.75} />
                  <span>{item.label}</span>
                  {item.badge > 0 && (
                    <span className="hm-nav-badge">{item.badge > 99 ? "99+" : item.badge}</span>
                  )}
                </button>
              );
            })}

            <DropdownMenu
              triggerClassName={`hm-nav-item ${activeTab === "profile" || activeTab === "admin" ? "active" : ""}`}
              triggerAriaLabel="Account menu"
              trigger={
                <>
                  <Avatar name={currentUser?.full_name} src={currentUser?.avatar_url} size={22} />
                  <span style={{ display: "inline-flex", alignItems: "center", gap: "2px" }}>
                    Me <ChevronDown size={12} strokeWidth={2} />
                  </span>
                </>
              }
            >
              {(close) => (
                <>
                  <div style={{ padding: "12px 14px", borderBottom: "1px solid var(--hm-divider)" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                      <Avatar name={currentUser?.full_name} src={currentUser?.avatar_url} size={42} />
                      <div style={{ minWidth: 0 }}>
                        <div style={{ fontWeight: 600, fontSize: "14px" }}>{currentUser?.full_name}</div>
                        <div
                          className="hm-text-secondary"
                          style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
                        >
                          {currentUser?.headline || currentUser?.college || currentUser?.email}
                        </div>
                      </div>
                    </div>
                    <button
                      type="button"
                      className="hm-btn-outline-blue"
                      style={{ width: "100%", marginTop: "10px", padding: "4px 12px", fontSize: "13px" }}
                      onClick={() => {
                        onSelectTab("profile");
                        close();
                      }}
                    >
                      View Profile
                    </button>
                  </div>

                  <div style={{ padding: "6px" }}>
                    <button
                      type="button"
                      role="menuitem"
                      className="hm-btn-ghost"
                      style={{ width: "100%", justifyContent: "flex-start" }}
                      onClick={() => {
                        onSelectTab("profile");
                        close();
                      }}
                    >
                      <UserRound size={16} strokeWidth={1.75} /> Profile & Verification
                    </button>
                    {currentUser?.is_admin && (
                      <button
                        type="button"
                        role="menuitem"
                        className="hm-btn-ghost"
                        style={{ width: "100%", justifyContent: "flex-start" }}
                        onClick={() => {
                          onSelectTab("admin");
                          close();
                        }}
                      >
                        <ShieldCheck size={16} strokeWidth={1.75} /> Admin Console
                      </button>
                    )}
                    <button
                      type="button"
                      role="menuitem"
                      className="hm-btn-ghost"
                      style={{ width: "100%", justifyContent: "flex-start" }}
                      onClick={() => {
                        onToggleTheme();
                        close();
                      }}
                    >
                      {theme === "dark" ? (
                        <>
                          <Sun size={16} strokeWidth={1.75} /> Light Mode
                        </>
                      ) : (
                        <>
                          <Moon size={16} strokeWidth={1.75} /> Dark Mode
                        </>
                      )}
                    </button>
                  </div>

                  <div style={{ padding: "6px", borderTop: "1px solid var(--hm-divider)" }}>
                    <button
                      type="button"
                      role="menuitem"
                      className="hm-btn-ghost"
                      style={{ width: "100%", justifyContent: "flex-start", color: "var(--hm-danger)" }}
                      onClick={() => {
                        close();
                        onLogout();
                      }}
                    >
                      <LogOut size={16} strokeWidth={1.75} /> Sign Out
                    </button>
                  </div>
                </>
              )}
            </DropdownMenu>
          </nav>
        </div>
      </header>

      {/* Mobile Bottom Navigation */}
      <nav className="hm-mobile-bottom-nav" aria-label="Mobile navigation">
        {[
          { id: "home", label: "Home", icon: Home },
          { id: "teammates", label: "Network", icon: Users },
          { id: "hackathons", label: "Hackathons", icon: BriefcaseBusiness },
          { id: "workspace", label: "Teams", icon: UsersRound },
          { id: "notifications", label: "Alerts", icon: Bell, badge: unreadNotifications },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              type="button"
              className={`hm-mobile-nav-btn ${activeTab === item.id ? "active" : ""}`}
              aria-current={activeTab === item.id ? "page" : undefined}
              onClick={() => onSelectTab(item.id)}
            >
              <Icon size={20} strokeWidth={1.75} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </>
  );
}
