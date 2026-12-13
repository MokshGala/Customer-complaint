import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

const NAV = {
  client: [["/client/tickets", "My tickets"], ["/client/new", "Report a problem"]],
  coordinator: [["/coordinator/inbox", "Inbox"], ["/coordinator/new", "New ticket"], ["/coordinator/clients", "Clients"], ["/manager", "Dashboard"]],
  technician: [["/technician/visits", "My visits"]],
  manager: [["/manager", "Dashboard"]],
};

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="app-name">
            <span className="logo" aria-hidden="true">SC</span>
            <span>Service Complaints</span>
          </div>
          <nav className="nav">
            {NAV[user.role].map(([to, label]) => (
              <NavLink key={to} to={to} className={({ isActive }) => (isActive ? "active" : "")}>
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="who">
            <span className="who-name">{user.name}</span>
            <span className="who-role">{user.role}</span>
            <button className="btn btn-ghost-light" onClick={async () => { await logout(); navigate("/login"); }}>
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className="page">
        <Outlet />
      </main>
    </>
  );
}
