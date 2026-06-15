import { Link, NavLink, useNavigate, Outlet } from "react-router-dom";
import { useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import AskAgroIntelPanel from "@/components/AskAgroIntelPanel";
import { MapTrifold, Atom, ShieldCheck, Bug, Stack, Gear, Sparkle, SignOut } from "@phosphor-icons/react";

const NAV = [
  { to: "/dashboard", label: "Dashboard", icon: MapTrifold, testid: "nav-dashboard" },
  { to: "/molecules", label: "Molecules", icon: Atom, testid: "nav-molecules" },
  { to: "/esg", label: "ESG Compliance", icon: ShieldCheck, testid: "nav-esg" },
  { to: "/pest-intelligence", label: "Pest Intelligence", icon: Bug, testid: "nav-pest" },
  { to: "/stock", label: "Stock Placement", icon: Stack, testid: "nav-stock" },
  { to: "/settings", label: "Settings", icon: Gear, testid: "nav-settings" },
];

export default function AppShell() {
  const { user, logout } = useAuth();
  const [askOpen, setAskOpen] = useState(false);
  const nav = useNavigate();

  if (user === undefined) {
    return (
      <div className="min-h-screen flex items-center justify-center text-zinc-500 font-mono-data text-sm">Loading session…</div>
    );
  }
  if (user === null) {
    nav("/login");
    return null;
  }

  return (
    <div className="min-h-screen flex bg-[#09090b] text-zinc-100">
      {/* Sidebar */}
      <aside className="w-56 shrink-0 border-r border-zinc-800 bg-[#09090b] flex flex-col" data-testid="app-sidebar">
        <div className="px-5 py-6 border-b border-zinc-800">
          <Link to="/dashboard" className="flex items-center gap-2" data-testid="logo-link">
            <div className="w-8 h-8 rounded-sm bg-[#C4F135] flex items-center justify-center glow-primary">
              <span className="font-display font-black text-black text-lg">A</span>
            </div>
            <div>
              <div className="font-display font-bold tracking-tight text-base">AgroIntel</div>
              <div className="overline text-[0.55rem]">Pesticide Intelligence</div>
            </div>
          </Link>
        </div>
        <nav className="flex-1 py-4 space-y-0.5">
          {NAV.map(({ to, label, icon: Icon, testid }) => (
            <NavLink
              key={to}
              to={to}
              data-testid={testid}
              className={({ isActive }) =>
                `flex items-center gap-3 px-5 py-2.5 text-sm transition-all duration-200 border-l-2 ${
                  isActive
                    ? "border-[#C4F135] text-white bg-zinc-900/60"
                    : "border-transparent text-zinc-400 hover:text-white hover:bg-zinc-900/40"
                }`
              }
            >
              <Icon size={18} weight="duotone" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="px-5 py-4 border-t border-zinc-800 text-xs text-zinc-500 font-mono-data">
          Source: public agri-data
        </div>
      </aside>

      {/* Main column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top bar */}
        <header className="h-14 border-b border-zinc-800 flex items-center justify-between px-5 bg-[#09090b]" data-testid="app-topbar">
          <div className="font-mono-data text-xs text-zinc-500">
            <span className="text-zinc-400">SYSTEM</span> · INDIA / PUNJAB · 2024 DATA · LIVE
          </div>
          <div className="flex items-center gap-3">
            <button
              data-testid="ask-agrointel-toggle"
              onClick={() => setAskOpen((s) => !s)}
              className="btn-primary flex items-center gap-2 text-xs"
            >
              <Sparkle size={14} weight="fill" />
              Ask AgroIntel
            </button>
            <div className="flex items-center gap-2 text-xs text-zinc-400 border border-zinc-800 px-3 py-1.5 rounded-sm" data-testid="user-chip">
              <div className="w-2 h-2 rounded-full bg-[#C4F135]" />
              <span className="font-mono-data">{user.email}</span>
              <button onClick={logout} title="Logout" className="ml-2 hover:text-white" data-testid="logout-btn">
                <SignOut size={14} />
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-auto">
          <Outlet />
        </main>
      </div>

      <AskAgroIntelPanel open={askOpen} onClose={() => setAskOpen(false)} />
    </div>
  );
}
