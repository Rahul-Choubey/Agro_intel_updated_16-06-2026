import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { PieChart, Pie, Cell, ResponsiveContainer, Legend } from "recharts";
import { ShieldCheck, Check, X, Warning, Plus } from "@phosphor-icons/react";

const MARKETS = [
  { v: "EU", label: "European Union" },
  { v: "US", label: "United States" },
  { v: "JP", label: "Japan" },
  { v: "IN", label: "India" },
];

const COLOR = {
  GREEN: { color: "#10B981", bg: "from-emerald-950/60 to-emerald-900/20", icon: Check },
  AMBER: { color: "#F59E0B", bg: "from-amber-950/60 to-amber-900/20", icon: Warning },
  RED:   { color: "#EF4444", bg: "from-red-950/60 to-red-900/20", icon: X },
};

export default function ESGChecker() {
  const [searchParams] = useSearchParams();
  const initialAi = searchParams.get("ai");
  const [aiId, setAiId] = useState(initialAi ? Number(initialAi) : null);
  const [market, setMarket] = useState("EU");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  // portfolio audit state
  const [portfolio, setPortfolio] = useState([]);
  const [auditResult, setAuditResult] = useState(null);
  const [auditLoading, setAuditLoading] = useState(false);

  const { data: molecules = [] } = useQuery({
    queryKey: ["molecules-all"],
    queryFn: async () => (await api.get("/molecules")).data,
  });

  async function runCheck(targetAi = aiId, targetMarket = market) {
    if (!targetAi) return;
    setLoading(true);
    setResult(null);
    try {
      const r = await api.get(`/esg/score?ai_id=${targetAi}&market=${targetMarket}`);
      setResult(r.data);
      // audit log
      api.post("/esg/log", {
        ai_id: targetAi,
        target_market: targetMarket,
        decision: r.data.decision,
        rules_fired: r.data.rules_fired.map((x) => x.rule_code),
      }).catch(() => {});
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (initialAi) runCheck(Number(initialAi), market);
    // eslint-disable-next-line
  }, []);

  async function runAudit() {
    if (portfolio.length === 0) return;
    setAuditLoading(true);
    setAuditResult(null);
    try {
      const r = await api.get(`/esg/portfolio-audit?ai_ids=${portfolio.join(",")}&market=${market}`);
      setAuditResult(r.data);
    } finally {
      setAuditLoading(false);
    }
  }

  return (
    <div className="p-8" data-testid="esg-page">
      <div className="mb-8">
        <div className="overline flex items-center gap-2"><ShieldCheck size={12} /> Core output 3</div>
        <h1 className="font-display font-bold tracking-tight text-3xl">ESG & Regulatory Pre-Check</h1>
        <p className="text-zinc-500 text-sm mt-1">Run a Green / Amber / Red audit on any molecule for any export market. Every rule that fires is shown.</p>
      </div>

      {/* Single-molecule check */}
      <div className="grid grid-cols-3 gap-4 mb-6" data-testid="esg-form">
        <div>
          <label className="overline block mb-1.5">Molecule</label>
          <select
            value={aiId || ""}
            onChange={(e) => setAiId(Number(e.target.value))}
            className="input-dark text-sm"
            data-testid="esg-molecule-select"
          >
            <option value="">Select a molecule…</option>
            {molecules.map((m) => (
              <option key={m.ai_id} value={m.ai_id}>{m.ai_name} ({m.category})</option>
            ))}
          </select>
        </div>
        <div>
          <label className="overline block mb-1.5">Target market</label>
          <select value={market} onChange={(e) => setMarket(e.target.value)} className="input-dark text-sm" data-testid="esg-market-select">
            {MARKETS.map((m) => <option key={m.v} value={m.v}>{m.label}</option>)}
          </select>
        </div>
        <div className="flex items-end">
          <button onClick={() => runCheck()} disabled={!aiId || loading} className="btn-primary w-full" data-testid="esg-check-btn">
            {loading ? "Evaluating…" : "Check Compliance →"}
          </button>
        </div>
      </div>

      {result && <ResultCard result={result} />}

      {/* Portfolio audit */}
      <div className="mt-12 border-t border-zinc-800 pt-8" data-testid="portfolio-audit-section">
        <div className="overline">Portfolio audit</div>
        <h2 className="font-display font-bold tracking-tight text-xl mb-2">Audit multiple molecules at once</h2>
        <p className="text-zinc-500 text-sm mb-4">Selected: {portfolio.length} molecules. Build a portfolio and audit against the target market.</p>

        <div className="grid grid-cols-3 gap-4">
          <div className="col-span-2 border border-zinc-800 rounded-sm p-4">
            <div className="overline mb-2">Build portfolio</div>
            <div className="flex flex-wrap gap-1.5 max-h-64 overflow-auto" data-testid="portfolio-pool">
              {molecules.map((m) => {
                const on = portfolio.includes(m.ai_id);
                return (
                  <button
                    key={m.ai_id}
                    onClick={() =>
                      setPortfolio((p) => (on ? p.filter((x) => x !== m.ai_id) : [...p, m.ai_id]))
                    }
                    data-testid={`portfolio-toggle-${m.ai_id}`}
                    className={`text-[11px] px-2 py-1 rounded-sm border transition-all ${
                      on
                        ? "border-[#C4F135] text-[#C4F135] bg-[#C4F135]/10"
                        : "border-zinc-800 text-zinc-400 hover:border-zinc-600 hover:text-white"
                    }`}
                  >
                    {on && <Check size={10} className="inline -mt-0.5 mr-0.5" />}
                    {m.ai_name}
                  </button>
                );
              })}
            </div>
            <div className="mt-3 flex items-center gap-2">
              <button onClick={runAudit} disabled={portfolio.length === 0 || auditLoading} className="btn-primary text-xs" data-testid="run-audit-btn">
                <Plus size={12} className="inline -mt-0.5 mr-0.5" />
                Run Portfolio Audit ({portfolio.length})
              </button>
              <button onClick={() => setPortfolio([])} className="btn-ghost text-xs" data-testid="clear-portfolio">Clear</button>
            </div>
          </div>

          <div className="border border-zinc-800 rounded-sm p-4 min-h-[280px]" data-testid="portfolio-result">
            <div className="overline mb-2">Result · {market}</div>
            {auditLoading && <div className="text-xs text-zinc-500 font-mono-data animate-pulse">Running audit…</div>}
            {!auditResult && !auditLoading && <div className="text-xs text-zinc-500">Select molecules and click Run Audit.</div>}
            {auditResult && (
              <>
                <div className="h-48">
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie
                        data={[
                          { name: "GREEN", value: auditResult.green },
                          { name: "AMBER", value: auditResult.amber },
                          { name: "RED", value: auditResult.red },
                        ]}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={42}
                        outerRadius={70}
                        stroke="#09090b"
                      >
                        <Cell fill="#10B981" />
                        <Cell fill="#F59E0B" />
                        <Cell fill="#EF4444" />
                      </Pie>
                      <Legend wrapperStyle={{ fontSize: 11, color: "#a1a1aa" }} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="text-xs font-mono-data mt-2 text-zinc-400">
                  GREEN {auditResult.pct_green}% · AMBER {auditResult.pct_amber}% · RED {auditResult.pct_red}%
                </div>
              </>
            )}
          </div>
        </div>

        {auditResult && auditResult.items.length > 0 && (
          <div className="mt-4 border border-zinc-800 rounded-sm overflow-hidden" data-testid="portfolio-items-table">
            <table className="data-table">
              <thead><tr><th>Molecule</th><th>Decision</th><th>Score</th><th>Rules fired</th></tr></thead>
              <tbody>
                {auditResult.items.sort((a, b) => a.score - b.score).map((it) => {
                  const c = COLOR[it.decision];
                  return (
                    <tr key={it.ai_id} data-testid={`audit-row-${it.ai_id}`}>
                      <td className="font-medium">{it.ai_name}</td>
                      <td>
                        <span className="font-mono-data text-xs px-2 py-0.5 rounded-sm" style={{ color: c.color, border: `1px solid ${c.color}55`, background: c.color + "11" }}>
                          {it.decision}
                        </span>
                      </td>
                      <td className="font-mono-data">{it.score}</td>
                      <td className="text-xs text-zinc-400">{it.rules_fired.join(", ") || "—"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function ResultCard({ result }) {
  const c = COLOR[result.decision];
  const Icon = c.icon;
  return (
    <div data-testid="esg-result" className={`border rounded-sm p-6 bg-gradient-to-br ${c.bg} animate-fade-in-up`} style={{ borderColor: c.color + "55" }}>
      <div className="flex items-center justify-between">
        <div>
          <div className="overline">Decision · {result.market}</div>
          <div className="flex items-center gap-3 mt-1">
            <Icon size={36} weight="bold" color={c.color} />
            <div>
              <div className="font-display font-black tracking-tight text-4xl" style={{ color: c.color }} data-testid="esg-decision">
                {result.decision}
              </div>
              <div className="text-zinc-400 text-sm font-mono-data">
                {result.molecule?.ai_name} · score {result.score}/100
              </div>
            </div>
          </div>
        </div>
        <div className="text-right">
          <div className="overline">Rules fired</div>
          <div className="font-mono-data text-4xl text-white" data-testid="esg-rules-count">{result.rules_fired.length}</div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 mt-6">
        <div className="border border-zinc-800 rounded-sm p-3 bg-zinc-950/60">
          <div className="overline mb-2">Rules that fired</div>
          {result.rules_fired.length === 0 ? (
            <div className="text-sm text-emerald-400 font-mono-data">No rules fired — fully clear.</div>
          ) : (
            <div className="space-y-2" data-testid="esg-rules-list">
              {result.rules_fired.map((r) => (
                <div key={r.rule_code} className="border-l-2 pl-2.5 py-1" style={{ borderColor: r.severity === "RED" ? "#EF4444" : "#F59E0B" }}>
                  <div className="text-sm font-medium">{r.rule_name}</div>
                  <div className="text-[11px] text-zinc-400">{r.description}</div>
                  {r.detail && <div className="text-[10px] text-zinc-500 font-mono-data mt-0.5">{r.detail}</div>}
                  <div className="overline mt-0.5" style={{ color: r.severity === "RED" ? "#EF4444" : "#F59E0B" }}>
                    {r.severity} · {r.rule_code}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border border-zinc-800 rounded-sm p-3 bg-zinc-950/60">
          <div className="overline mb-2">Regulatory status</div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            {result.regulatory_status.map((s) => (
              <div key={s.jurisdiction} className="flex items-center justify-between border border-zinc-800 px-2 py-1.5 rounded-sm">
                <span className="font-mono-data">{s.jurisdiction}</span>
                <span style={{ color: s.status === "registered" ? "#10B981" : s.status === "restricted" ? "#F59E0B" : "#EF4444" }} className="font-mono-data text-[11px]">
                  {s.status}
                </span>
              </div>
            ))}
          </div>
          {result.mrl_comparison && result.mrl_comparison.length > 0 && (
            <>
              <div className="overline mt-3 mb-1">MRL (mg/kg) · top 5</div>
              <table className="w-full text-[11px] font-mono-data">
                <thead><tr className="text-zinc-500"><th className="text-left">Country</th><th className="text-right">MRL</th></tr></thead>
                <tbody>
                  {result.mrl_comparison.slice(0, 5).map((m, i) => (
                    <tr key={i} className="border-t border-zinc-800/50">
                      <td className="py-0.5">{m.country_code}</td>
                      <td className="text-right">{m.mrl_mg_per_kg}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      </div>
      <div className="text-[11px] text-zinc-500 mt-3 font-mono-data">Auditable · every decision is logged.</div>
    </div>
  );
}
