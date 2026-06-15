import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { formatErr } from "@/lib/api";

export default function Register() {
  const { register } = useAuth();
  const [form, setForm] = useState({ email: "", password: "", full_name: "", company: "" });
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function submit(e) {
    e.preventDefault();
    setErr(null);
    setLoading(true);
    try {
      await register(form.email, form.password, form.full_name, form.company);
      nav("/dashboard");
    } catch (x) {
      setErr(formatErr(x.response?.data?.detail) || x.message);
    } finally {
      setLoading(false);
    }
  }

  function bind(k) {
    return { value: form[k], onChange: (e) => setForm((f) => ({ ...f, [k]: e.target.value })) };
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#09090b] text-zinc-100 px-6">
      <div className="w-full max-w-sm">
        <div className="overline mb-2">Create account</div>
        <h2 className="font-display font-bold tracking-tight text-3xl mb-6">Join AgroIntel.</h2>
        <form onSubmit={submit} className="space-y-3" data-testid="register-form">
          <input data-testid="reg-name" {...bind("full_name")} placeholder="Full name" className="input-dark" required />
          <input data-testid="reg-company" {...bind("company")} placeholder="Company" className="input-dark" />
          <input data-testid="reg-email" {...bind("email")} type="email" placeholder="Work email" className="input-dark" required />
          <input data-testid="reg-password" {...bind("password")} type="password" placeholder="Password (6+ chars)" className="input-dark" required minLength={6} />
          {err && <div data-testid="register-error" className="text-[#EF4444] text-xs">{err}</div>}
          <button type="submit" disabled={loading} className="btn-primary w-full" data-testid="register-submit">
            {loading ? "Creating…" : "Create account →"}
          </button>
        </form>
        <div className="mt-4 text-xs text-zinc-500">
          Already have an account?{" "}
          <Link to="/login" className="text-[#C4F135] hover:underline" data-testid="login-link">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
}
