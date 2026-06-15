import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { LineChart, Line, ResponsiveContainer, XAxis, YAxis, Tooltip, CartesianGrid, ReferenceLine } from "recharts";
import { Warning, Bug, Leaf } from "@phosphor-icons/react";

const RISK_COLORS = { LOW: "#10B981", MODERATE: "#84cc16", HIGH: "#F59E0B", SEVERE: "#EF4444" };

export default function PestIntelligence() {
  const [districtId, setDistrictId] = useState("");
  const [pestId, setPestId] = useState(1);
  const [cropId, setCropId] = useState("");

  const { data: districts = [] } = useQuery({ queryKey: ["districts"], queryFn: async () => (await api.get("/districts")).data });
  const { data: pests = [] } = useQuery({ queryKey: ["pests"], queryFn: async () => (await api.get("/pests")).data });
  const { data: crops = [] } = useQuery({ queryKey: ["crops"], queryFn: async () => (await api.get("/crops")).data });

  const { data: riskRows = [] } = useQuery({
    queryKey: ["pest-risk-curve", pestId, districtId],
    queryFn: async () => {
      const params = new URLSearchParams({ pest_id: pestId });
      if (districtId) params.set("district_id", districtId);
      params.set("weeks", "12");
      return (await api.get(`/pest-risk?${params}`)).data;
    },
  });

  // average risk per week across all districts (if no district selected) or just one
  const curveData = (() => {
    const byWeek = {};
    riskRows.forEach((r) => {
      if (!byWeek[r.week_start]) byWeek[r.week_start] = { week: r.week_start, sum: 0, n: 0, max: 0 };
      byWeek[r.week_start].sum += r.risk_score;
      byWeek[r.week_start].n += 1;
      if (r.risk_score > byWeek[r.week_start].max) byWeek[r.week_start].max = r.risk_score;
    });
    return Object.values(byWeek)
      .sort((a, b) => a.week.localeCompare(b.week))
      .map((d) => ({ week: d.week.slice(5), risk: Number((d.sum / d.n).toFixed(2)), max: Number(d.max.toFixed(2)) }));
  })();

  const peakRisk = curveData.reduce((m, r) => (r.max > m ? r.max : m), 0);
  const peakLevel = peakRisk < 3 ? "LOW" : peakRisk < 5 ? "MODERATE" : peakRisk < 7.5 ? "HIGH" : "SEVERE";
  const districtName = districts.find((d) => d.district_id === Number(districtId))?.district_name;
  const pestName = pests.find((p) => p.pest_id === Number(pestId))?.pest_name;

  // recommendations
  const { data: recs = [] } = useQuery({
    queryKey: ["recs", pestId, cropId, districtId],
    queryFn: async () => {
      const params = new URLSearchParams({ pest_id: pestId });
      if (cropId) params.set("crop_id", cropId);
      if (districtId) params.set("district_id", districtId);
      return (await api.get(`/recommend/molecules?${params}`)).data;
    },
  });

  // Set default crop based on selected pest
  useEffect(() => {
    if (!pestId || !pests.length || !crops.length) return;
    const pest = pests.find((p) => p.pest_id === Number(pestId));
    if (!pest) return;
    const first = (pest.affected_crops || "").split(";")[0]?.trim();
    const c = crops.find((x) => x.crop_name === first);
    if (c) setCropId(c.crop_id);
  }, [pestId, pests, crops]);

  return (
    <div className="p-8" data-testid="pest-intelligence-page">
      <div className="mb-6">
        <div className="overline flex items-center gap-2"><Bug size={12} /> Core output 2</div>
        <h1 className="font-display font-bold tracking-tight text-3xl">Pest Intelligence</h1>
        <p className="text-zinc-500 text-sm mt-1">Forecast pest outbreaks and get ranked, ESG-aware molecule recommendations.</p>
      </div>

      <div className="grid grid-cols-4 gap-3 mb-6" data-testid="pest-filters">
        <div>
          <label className="overline block mb-1">District</label>
          <select value={districtId} onChange={(e) => setDistrictId(e.target.value)} className="input-dark text-sm" data-testid="pest-district">
            <option value="">All districts (avg)</option>
            {districts.filter((d) => d.district_id !== 1).map((d) => (
              <option key={d.district_id} value={d.district_id}>{d.district_name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="overline block mb-1">Pest</label>
          <select value={pestId} onChange={(e) => setPestId(Number(e.target.value))} className="input-dark text-sm" data-testid="pest-select">
            {pests.map((p) => <option key={p.pest_id} value={p.pest_id}>{p.pest_name}</option>)}
          </select>
        </div>
        <div>
          <label className="overline block mb-1">Crop</label>
          <select value={cropId} onChange={(e) => setCropId(e.target.value)} className="input-dark text-sm" data-testid="pest-crop">
            <option value="">Any</option>
            {crops.map((c) => <option key={c.crop_id} value={c.crop_id}>{c.crop_name}</option>)}
          </select>
        </div>
      </div>

      {peakRisk >= 7 && (
        <div className="border rounded-sm p-3 mb-4 flex items-center gap-3 bg-red-950/30" style={{ borderColor: RISK_COLORS[peakLevel] + "66" }} data-testid="pest-alert">
          <Warning size={20} color={RISK_COLORS[peakLevel]} />
          <div>
            <div className="font-medium" style={{ color: RISK_COLORS[peakLevel] }}>
              {pestName} outbreak building {districtName ? `in ${districtName}` : "across Punjab"} — peak {peakRisk.toFixed(1)}/10 ({peakLevel})
            </div>
            <div className="text-xs text-zinc-400">Recommended action: review molecule rankings below and pre-position stock.</div>
          </div>
        </div>
      )}

      <div className="border border-zinc-800 rounded-sm p-4 mb-6" data-testid="pest-risk-chart">
        <div className="overline mb-2">Risk over next 12 weeks · {pestName}</div>
        <div className="h-64">
          <ResponsiveContainer>
            <LineChart data={curveData}>
              <CartesianGrid stroke="#27272a" strokeDasharray="3 3" />
              <XAxis dataKey="week" tick={{ fontSize: 10, fill: "#71717a" }} />
              <YAxis domain={[0, 10]} tick={{ fontSize: 10, fill: "#71717a" }} />
              <Tooltip contentStyle={{ background: "#09090b", border: "1px solid #27272a", borderRadius: 2 }} />
              <ReferenceLine y={7.5} stroke="#EF4444" strokeDasharray="3 3" label={{ value: "Severe", fill: "#EF4444", fontSize: 10 }} />
              <ReferenceLine y={5} stroke="#F59E0B" strokeDasharray="3 3" label={{ value: "High", fill: "#F59E0B", fontSize: 10 }} />
              <Line type="monotone" dataKey="risk" stroke="#C4F135" strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="max" stroke="#0E7C7B" strokeWidth={1.5} dot={false} strokeDasharray="4 4" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="overline mb-2 flex items-center gap-2"><Leaf size={12} /> Ranked molecule recommendations</div>
      <div className="grid grid-cols-3 gap-3" data-testid="pest-recommendations">
        {recs.length === 0 && <div className="text-sm text-zinc-500">No recommendations yet for this pest × crop combination.</div>}
        {recs.map((r) => {
          const esgClass = r.esg_score >= 80 ? "text-emerald-400 border-emerald-900/60 bg-emerald-950/30" : r.esg_score >= 60 ? "text-amber-400 border-amber-900/60 bg-amber-950/30" : "text-red-400 border-red-900/60 bg-red-950/30";
          return (
            <div key={`${r.ai_id}-${r.crop_id || "x"}-${r.pest_id || "x"}`} className={`border border-zinc-800 rounded-sm p-4 ${r.rank === 1 ? "ring-1 ring-[#C4F135]/50" : ""}`} data-testid={`rec-${r.ai_id}`}>
              <div className="flex items-center justify-between mb-2">
                <div className="overline">Rank #{r.rank}</div>
                {r.rank === 1 && <span className="text-[10px] text-[#C4F135] font-mono-data">TOP PICK</span>}
              </div>
              <div className="font-display font-bold tracking-tight text-lg">{r.ai_name}</div>
              <div className="text-[11px] text-zinc-500 font-mono-data">{r.moa_class}</div>
              <div className="grid grid-cols-2 gap-2 my-3 text-xs">
                <div className="border border-zinc-800 rounded-sm p-2">
                  <div className="overline">Efficacy</div>
                  <div className="font-mono-data text-lg">{r.efficacy_pct}%</div>
                </div>
                <div className={`border rounded-sm p-2 ${esgClass}`}>
                  <div className="overline" style={{ color: "currentColor" }}>ESG</div>
                  <div className="font-mono-data text-lg">{r.esg_score}</div>
                </div>
              </div>
              <div className="text-xs text-zinc-400 leading-relaxed">{r.rationale}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
