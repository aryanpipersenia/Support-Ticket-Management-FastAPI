import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { label } from "../constants";
import { initials } from "../utils/format";

// Persistent shell: brand, role-aware navigation, current user and logout.
export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const navItems = [
    { to: "/", label: "Dashboard", end: true },
    { to: "/tickets", label: "Tickets" },
    ...(user?.role === "CUSTOMER" ? [{ to: "/tickets/new", label: "New ticket" }] : []),
    ...(user?.role === "ADMIN" ? [{ to: "/users", label: "Users" }] : []),
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">SD</span>
          <span className="brand-name">SupportDesk</span>
        </div>
        <nav className="nav">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="user-chip">
            <span className="avatar">{initials(user?.full_name)}</span>
            <span className="user-meta">
              <span className="user-name">{user?.full_name}</span>
              <span className="user-role">{label(user?.role)}</span>
            </span>
          </div>
          <button type="button" className="btn btn-ghost btn-block" onClick={handleLogout}>
            Log out
          </button>
        </div>
      </aside>

      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
