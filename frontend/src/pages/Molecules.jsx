import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { MagnifyingGlass } from "@phosphor-icons/react";

const EU_DOT = {
  registered: { color: "#10B981", glow: "glow-green", label: "EU OK" },
  restricted: { color: "#F59E0B", glow: "glow-amber", label: "EU restricted" },
  banned: { color: "#EF4444", glow: "glow-red", label: "EU banned" },
  unknown: { color: "#52525b", glow: "", label: "—" },
};

export default function Molecules() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("");

  const { data: rows = [], isLoading } = useQuery({
    queryKey: ["molecules", search, category, status],
    queryFn: async () =>
      (
        await api.get("/molecules", {
          params: {
            search: search || undefined,
            category: category || undefined,
            status: status || undefined,
          },
        })
      ).data,
  });

  const moas = useMemo(() => Array.from(new Set(rows.map((r) => r.moa_class))).sort(), [rows]);

  return (
    <div className="p-8" data-testid="molecules-page">
      <div className="flex items-end justify-between mb-6">
        <div>
          <div className="overline">Catalog</div>
          <h1 className="font-display font-bold tracking-tight text-3xl">Molecules</h1>
          <p className="text-zinc-500 text-sm mt-1">35 active ingredients · {rows.length} shown</p>
        </div>
      </div>

      <div className="flex items-center gap-3 mb-4" data-testid="molecules-filters">
        <div className="relative flex-1 max-w-md">
          <MagnifyingGlass size={14} className="absolute left-3 top-3 text-zinc-500" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search molecules…"
            className="input-dark pl-8 text-sm"
            data-testid="molecules-search"
          />
        </div>
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="input-dark text-sm w-40" data-testid="molecules-category">
          <option value="">All categories</option>
          <option>Insecticide</option>
          <option>Fungicide</option>
          <option>Herbicide</option>
          <option>PGR</option>
          <option>Bio</option>
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="input-dark text-sm w-40" data-testid="molecules-status">
          <option value="">All India status</option>
          <option value="registered">Registered</option>
          <option value="restricted">Restricted</option>
          <option value="banned">Banned</option>
        </select>
      </div>

      <div className="border border-zinc-800 rounded-sm overflow-hidden">
        <table className="data-table" data-testid="molecules-table">
          <thead>
            <tr>
              <th>ESG</th>
              <th>Name</th>
              <th>Category</th>
              <th>MoA Class</th>
              <th>WHO</th>
              <th>India Status</th>
              <th>CAS</th>
            </tr>
          </thead>
          <tbody>
            {isLoading && (
              <tr><td colSpan={7} className="text-center text-zinc-500 py-8 font-mono-data text-xs">Loading…</td></tr>
            )}
            {!isLoading && rows.length === 0 && (
              <tr><td colSpan={7} className="text-center text-zinc-500 py-8">No molecules match.</td></tr>
            )}
            {rows.map((r) => {
              const dot = EU_DOT[r.eu_status] || EU_DOT.unknown;
              return (
                <tr key={r.ai_id} data-testid={`molecule-row-${r.ai_id}`} className="cursor-pointer">
                  <td>
                    <span
                      className={`inline-block w-2 h-2 rounded-full ${dot.glow}`}
                      style={{ background: dot.color }}
                      title={dot.label}
                    />
                  </td>
                  <td>
                    <Link to={`/molecules/${r.ai_id}`} className="font-medium hover:text-[#C4F135] transition-colors" data-testid={`molecule-link-${r.ai_id}`}>
                      {r.ai_name}
                    </Link>
                  </td>
                  <td className="text-zinc-400">{r.category}</td>
                  <td className="text-zinc-400 font-mono-data text-xs">{r.moa_class}</td>
                  <td className="font-mono-data text-xs">{r.who_hazard_class || "—"}</td>
                  <td>
                    <StatusBadge status={r.india_status} />
                  </td>
                  <td className="font-mono-data text-xs text-zinc-500">{r.cas_number || "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="mt-3 text-[11px] text-zinc-500 font-mono-data">Source: public agricultural data · MoA classes per IRAC / FRAC / HRAC.</div>
    </div>
  );
}

function StatusBadge({ status }) {
  const map = {
    registered: { bg: "bg-emerald-950/40", color: "text-emerald-400", border: "border-emerald-900/60" },
    restricted: { bg: "bg-amber-950/40", color: "text-amber-400", border: "border-amber-900/60" },
    banned: { bg: "bg-red-950/40", color: "text-red-400", border: "border-red-900/60" },
  };
  const m = map[status] || { bg: "bg-zinc-900", color: "text-zinc-400", border: "border-zinc-800" };
  return (
    <span className={`text-[11px] px-2 py-0.5 rounded-sm border font-mono-data ${m.bg} ${m.color} ${m.border}`}>
      {status}
    </span>
  );
}
