import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, fmtNum } from "@/lib/api";
import { Stack, Lightning } from "@phosphor-icons/react";

const ACTION_STYLE = {
  ACT_NOW: { color: "#EF4444", bg: "bg-red-950/30 border-red-900/60", label: "ACT NOW" },
  MONITOR: { color: "#F59E0B", bg: "bg-amber-950/30 border-amber-900/60", label: "MONITOR" },
  HOLD: { color: "#10B981", bg: "bg-emerald-950/30 border-emerald-900/60", label: "HOLD" },
};

export default function StockPlacement() {
  const [searchParams] = useSearchParams();
  const initialAi = searchParams.get("ai");
  const [aiId, setAiId] = useState(initialAi ? Number(initialAi) : 1);
  const [horizon, setHorizon] = useState(12);

  const { data: molecules = [] } = useQuery({ queryKey: ["molecules-all"], queryFn: async () => (await api.get("/molecules")).data });
  const { data: rows = [] } = useQuery({
    queryKey: ["stock", aiId, horizon],
    queryFn: async () => (await api.get(`/stock/recommendations?ai_id=${aiId}&horizon_weeks=${horizon}`)).data,
    enabled: !!aiId,
  });

  const actCount = rows.filter((r) => r.action === "ACT_NOW").length;
  const monCount = rows.filter((r) => r.action === "MONITOR").length;
  const aiName = molecules.find((m) => m.ai_id === aiId)?.ai_name;

  return (
    <div className="p-8" data-testid="stock-page">
      <div className="mb-6">
        <div className="overline flex items-center gap-2"><Stack size={12} /> Core output 1</div>
        <h1 className="font-display font-bold tracking-tight text-3xl">Stock Placement</h1>
        <p className="text-zinc-500 text-sm mt-1">District-level placement priorities, blending pest pressure, demand, and ESG positioning.</p>
      </div>

      <div className="grid grid-cols-4 gap-3 mb-6">
        <div className="col-span-2">
          <label className="overline block mb-1">Molecule</label>
          <select value={aiId} onChange={(e) => setAiId(Number(e.target.value))} className="input-dark text-sm" data-testid="stock-molecule">
            {molecules.map((m) => <option key={m.ai_id} value={m.ai_id}>{m.ai_name}</option>)}
          </select>
        </div>
        <div>
          <label className="overline block mb-1">Horizon</label>
          <select value={horizon} onChange={(e) => setHorizon(Number(e.target.value))} className="input-dark text-sm" data-testid="stock-horizon">
            <option value={4}>4 weeks</option>
            <option value={8}>8 weeks</option>
            <option value={12}>12 weeks</option>
          </select>
        </div>
      </div>

      <div className="border-l-2 border-[#C4F135] pl-3 mb-6 flex items-center gap-3" data-testid="stock-summary">
        <Lightning size={24} weight="fill" className="text-[#C4F135]" />
        <div>
          <div className="font-display font-bold text-lg">
            {actCount} district{actCount === 1 ? "" : "s"} need{actCount === 1 ? "s" : ""} action this week
          </div>
          <div className="text-xs text-zinc-500 font-mono-data">{aiName} · {monCount} on monitor</div>
        </div>
      </div>

      <div className="space-y-2" data-testid="stock-list">
        {rows.map((r) => {
          const a = ACTION_STYLE[r.action] || ACTION_STYLE.HOLD;
          return (
            <div key={r.district_id} className={`border rounded-sm p-4 grid grid-cols-12 gap-4 items-center ${a.bg}`} data-testid={`stock-row-${r.district_id}`}>
              <div className="col-span-3">
                <div className="overline">District</div>
                <div className="font-display font-bold text-lg">{r.district_name}</div>
              </div>
              <div className="col-span-2">
                <div className="overline">Priority</div>
                <div className="flex items-center gap-2">
                  <div className="font-mono-data text-2xl" style={{ color: a.color }}>{Math.round(r.priority_score)}</div>
                  <div className="flex-1 h-1.5 bg-zinc-800 rounded-sm overflow-hidden">
                    <div className="h-full" style={{ width: `${r.priority_score}%`, background: a.color }} />
                  </div>
                </div>
              </div>
              <div className="col-span-2">
                <div className="overline">Action</div>
                <span className="font-mono-data text-xs px-2 py-1 rounded-sm border inline-block" style={{ color: a.color, borderColor: a.color + "55" }}>
                  {a.label}
                </span>
              </div>
              <div className="col-span-1">
                <div className="overline">Units</div>
                <div className="font-mono-data text-sm">{fmtNum(r.recommended_units, { dp: 0 })}</div>
              </div>
              <div className="col-span-4 text-xs text-zinc-400 leading-relaxed">
                <div className="overline mb-0.5">Reasoning</div>
                {r.reasoning}
              </div>
            </div>
          );
        })}
        {rows.length === 0 && <div className="text-sm text-zinc-500 text-center py-6">No recommendations for this molecule.</div>}
      </div>
    </div>
  );
}
