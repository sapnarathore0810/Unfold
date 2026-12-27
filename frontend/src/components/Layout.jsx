import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { BarChart3, ChevronsLeft, ChevronsRight, Files, FlaskConical, LayoutDashboard, Menu, Upload, X } from "lucide-react";
import { api } from "../services/api";

const links = [
  ["/workspace", "Overview", LayoutDashboard],
  ["/upload", "Upload Documents", Upload],
  ["/history", "Document History", Files],
  ["/analytics", "Analytics", BarChart3],
  ["/evaluation", "Evaluation", FlaskConical],
];

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <div className="brand-mark" aria-hidden="true"><span /><span /></div>
      <div>
        <div className="text-lg font-semibold tracking-tight text-white">Unfold</div>
        <div className="text-xs text-white/55">Beyond paperwork.</div>
      </div>
    </div>
  );
}

export default function Layout() {
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [connection, setConnection] = useState("checking");
  useEffect(() => {
    api.health().then(() => setConnection("connected")).catch(() => setConnection("offline"));
  }, []);

  const nav = (
    <nav className="workspace-nav" aria-label="Workspace navigation">
      <div className="workspace-nav-label">Workspace</div>
      {links.map(([to, label, Icon]) => (
        <NavLink key={to} to={to} end={to === "/workspace"} onClick={() => setOpen(false)}
          className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
          <Icon size={18} /><span>{label}</span>
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className={`app-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      <aside className="sidebar">
        <Brand />{nav}
        <div className="sidebar-bottom">
          <div className={`connection ${connection}`}><span />{connection === "connected" ? "Backend connected" : connection === "offline" ? "Backend offline" : "Checking backend"}</div>
          <button className="collapse-toggle" onClick={() => setCollapsed((value) => !value)} aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}>
            {collapsed ? <ChevronsRight /> : <ChevronsLeft />}
          </button>
        </div>
      </aside>
      {open && <div className="mobile-panel" role="dialog" aria-modal="true"><div className="flex justify-between"><Brand /><button onClick={() => setOpen(false)} aria-label="Close menu"><X /></button></div>{nav}<button className="text-left mt-6 text-sm" onClick={() => setOpen(false)}>Close</button></div>}
      <main className="main-content">
        <header className="mobile-header"><button onClick={() => setOpen(true)} aria-label="Open menu"><Menu /></button><Brand /></header>
        <Outlet />
      </main>
    </div>
  );
}
