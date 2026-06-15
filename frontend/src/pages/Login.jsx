import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { formatErr } from "@/lib/api";
import { MapTrifold, ShieldCheck, Bug } from "@phosphor-icons/react";

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("analyst@agrointel.in");
  const [password, setPassword] = useState("Analyst@123");
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function submit(e) {
    e.preventDefault();
    setErr(null);
    setLoading(true);
    try {
      await login(email, password);
      nav("/dashboard");
    } catch (x) {
      setErr(formatErr(x.response?.data?.detail) || x.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex bg-[#09090b] text-zinc-100">
      {/* Left — hero */}
      <div
        className="hidden md:flex flex-1 relative overflow-hidden flex-col justify-between p-10"
        style={{
          backgroundImage:
            "linear-gradient(rgba(9,9,11,0.78), rgba(9,9,11,0.92)), url(https://images.unsplash.com/photo-1535379453347-1ffd615e2e08?w=1600&q=80)",
          backgroundSize: "cover",
          backgroundPosition: "center",
        }}
      >
        <div>
          <div className="flex items-center gap-3 mb-12">
            <div className="w-10 h-10 rounded-sm bg-[#C4F135] flex items-center justify-center glow-primary">
              <span className="font-display font-black text-black text-xl">A</span>
            </div>
            <div className="font-display font-bold tracking-tight text-2xl">AgroIntel</div>
          </div>
          <div className="overline mb-4">Market Intelligence Platform</div>
          <h1 className="font-display font-black tracking-tight leading-[0.95] text-5xl lg:text-6xl">
            Where field force <br />
            should be, <span className="text-[#C4F135]">today.</span>
          </h1>
          <p className="text-zinc-400 mt-6 max-w-md leading-relaxed">
            Pest forecasts, ESG-aware molecule recommendations, and stock priorities — built on
            public agricultural data for the Indian agrochemical industry.
          </p>
        </div>

        <div className="grid grid-cols-3 gap-3 mt-10 max-w-2xl">
          <FeatureCard icon={MapTrifold} title="Stock placement" desc="Per-district demand forecasts" />
          <FeatureCard icon={Bug} title="Pest → Molecule" desc="ESG-ranked recommendations" />
          <FeatureCard icon={ShieldCheck} title="ESG pre-check" desc="Green / Amber / Red audit" />
        </div>
      </div>

      {/* Right — auth form */}
      <div className="w-full md:w-[440px] flex flex-col justify-center px-10 border-l border-zinc-800">
        <div className="overline mb-2">Sign in</div>
        <h2 className="font-display font-bold tracking-tight text-3xl mb-1">Welcome back.</h2>
        <p className="text-zinc-500 text-sm mb-8">Use the demo credentials or your own account.</p>

        <form onSubmit={submit} className="space-y-4" data-testid="login-form">
          <div>
            <label className="overline block mb-1.5">Email</label>
            <input
              data-testid="login-email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              type="email"
              className="input-dark"
              required
            />
          </div>
          <div>
            <label className="overline block mb-1.5">Password</label>
            <input
              data-testid="login-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              type="password"
              className="input-dark"
              required
            />
          </div>
          {err && (
            <div data-testid="login-error" className="text-[#EF4444] text-xs font-mono-data border border-red-900/50 bg-red-950/30 px-2 py-1.5 rounded-sm">
              {err}
            </div>
          )}
          <button type="submit" disabled={loading} className="btn-primary w-full" data-testid="login-submit">
            {loading ? "Signing in…" : "Sign in →"}
          </button>
        </form>

        <div className="mt-6 text-xs text-zinc-500">
          New here?{" "}
          <Link to="/register" className="text-[#C4F135] hover:underline" data-testid="register-link">
            Create an account
          </Link>
        </div>

        <div className="mt-10 border-t border-zinc-800 pt-4 text-[11px] font-mono-data text-zinc-600">
          DEMO · analyst@agrointel.in / Analyst@123
        </div>
      </div>
    </div>
  );
}

function FeatureCard({ icon: Icon, title, desc }) {
  return (
    <div className="glass p-3 rounded-sm">
      <Icon size={18} weight="duotone" className="text-[#C4F135]" />
      <div className="mt-2 font-display font-semibold text-sm">{title}</div>
      <div className="text-[11px] text-zinc-400 mt-0.5">{desc}</div>
    </div>
  );
}
