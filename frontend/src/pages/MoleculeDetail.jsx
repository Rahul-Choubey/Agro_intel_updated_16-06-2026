import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, fmtNum } from "@/lib/api";
import {
  LineChart, Line, BarChart, Bar, ResponsiveContainer, XAxis, YAxis, Tooltip, Area, ComposedChart, CartesianGrid,
} from "recharts";
import { ArrowLeft } from "@phosphor-icons/react";

const TABS = ["Overview", "Consumption", "Regulatory", "Forecast", "Products", "Pests"];

const REG_COLOR = {
  registered: { color: "#10B981", label: "Registered" },
  restricted: { color: "#F59E0B", label: "Restricted" },
  banned: { color: "#EF4444", label: "Banned" },
  under_review: { color: "#6366F1", label: "Under review" },
};

export default function MoleculeDetail() {
  const { id } = useParams();
  const [tab, setTab] = useState("Overview");
  const [district, setDistrict] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["molecule", id],
    queryFn: async () => (await api.get(`/molecules/${id}`)).data,
  });
  const { data: consumption } = useQuery({
    queryKey: ["molecule-consumption", id],
    queryFn: async () => (await api.get(`/molecules/${id}/consumption`)).data,
  });
  const { data: districts } = useQuery({
    queryKey: ["districts"],
    queryFn: async () => (await api.get("/districts")).data,
  });
  const { data: forecast } = useQuery({
    queryKey: ["molecule-forecast", id, district],
    queryFn: async () => (await api.get(`/molecules/${id}/forecast${district ? `?district_id=${district}` : ""}`)).data,
  });

  if (isLoading || !data) {
    return <div className="p-8 text-zinc-500 font-mono-data text-sm">Loading molecule…</div>;
  }

  const ai = data.molecule;

  return (
    <div className="p-8" data-testid="molecule-detail-page">
      <Link to="/molecules" className="inline-flex items-center gap-1 text-xs text-zinc-500 hover:text-[#C4F135] mb-3" data-testid="molecule-back">
        <ArrowLeft size={12} /> Back to molecules
      </Link>
      <div className="flex items-end justify-between mb-6">
        <div>
          <div className="overline">{ai.category}</div>
          <h1 className="font-display font-bold tracking-tight text-3xl">{ai.ai_name}</h1>
          <div className="text-zinc-500 text-sm mt-1 font-mono-data">
            CAS {ai.cas_number || "—"} · {ai.moa_class} · WHO {ai.who_hazard_class}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {ai.pan_hhp_flag && <Flag label="PAN HHP" color="#F59E0B" />}
          {ai.stockholm_pop_flag && <Flag label="Stockholm POP" color="#EF4444" />}
          <Flag label={`India ${ai.india_status}`} color={ai.india_status === "registered" ? "#10B981" : ai.india_status === "restricted" ? "#F59E0B" : "#EF4444"} />
        </div>
      </div>

      <div className="flex items-center gap-1 border-b border-zinc-800 mb-6" data-testid="molecule-tabs">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            data-testid={`tab-${t.toLowerCase()}`}
            className={`px-4 py-2 text-sm transition-all border-b-2 -mb-px ${
              tab === t ? "border-[#C4F135] text-white" : "border-transparent text-zinc-500 hover:text-zinc-200"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "Overview" && (
        <div className="grid grid-cols-3 gap-6">
          <div className="col-span-2 space-y-4">
            <Card title="Description">
              <p className="text-sm text-zinc-300 leading-relaxed">{ai.description || "—"}</p>
            </Card>
            <Card title="ESG flags">
              <div className="grid grid-cols-2 gap-2 text-sm">
                <KV k="WHO class" v={ai.who_hazard_class || "—"} />
                <KV k="PAN HHP" v={ai.pan_hhp_flag ? "Yes" : "No"} />
                <KV k="Stockholm POP" v={ai.stockholm_pop_flag ? "Yes" : "No"} />
                <KV k="India status" v={ai.india_status} />
              </div>
            </Card>
          </div>
          <Card title="Quick links">
            <Link to={`/esg?ai=${ai.ai_id}`} className="block text-sm text-[#C4F135] hover:underline" data-testid="quicklink-esg">
              → Run ESG check
            </Link>
            <Link to={`/stock?ai=${ai.ai_id}`} className="block text-sm text-[#C4F135] hover:underline mt-1" data-testid="quicklink-stock">
              → View stock priorities
            </Link>
          </Card>
        </div>
      )}

      {tab === "Consumption" && consumption && (
        <div className="grid grid-cols-2 gap-6">
          <Card title="By district (₹ crore)">
            <div className="h-72">
              <ResponsiveContainer>
                <BarChart data={consumption.by_district.slice(0, 10).map(r => ({...r, value: Number((r.value/100).toFixed(2))}))} layout="vertical">
                  <XAxis type="number" tick={{ fontSize: 10, fill: "#71717a" }} />
                  <YAxis type="category" dataKey="district" width={90} tick={{ fontSize: 11, fill: "#a1a1aa" }} />
                  <Tooltip contentStyle={{ background: "#09090b", border: "1px solid #27272a", borderRadius: 2 }} />
                  <Bar dataKey="value" fill="#C4F135" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card title="By crop (₹ crore)">
            <div className="h-72">
              <ResponsiveContainer>
                <BarChart data={consumption.by_crop.slice(0, 10).map(r => ({...r, value: Number((r.value/100).toFixed(2))}))} layout="vertical">
                  <XAxis type="number" tick={{ fontSize: 10, fill: "#71717a" }} />
                  <YAxis type="category" dataKey="crop" width={90} tick={{ fontSize: 11, fill: "#a1a1aa" }} />
                  <Tooltip contentStyle={{ background: "#09090b", border: "1px solid #27272a", borderRadius: 2 }} />
                  <Bar dataKey="value" fill="#0E7C7B" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}

      {tab === "Regulatory" && (
        <div className="grid grid-cols-4 gap-4" data-testid="molecule-regulatory">
          {data.regulatory_status.map((r) => {
            const c = REG_COLOR[r.status] || { color: "#52525b", label: r.status };
            return (
              <Card key={r.jurisdiction} title={r.jurisdiction}>
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ background: c.color, boxShadow: `0 0 8px ${c.color}` }} />
                  <span className="text-sm font-mono-data" style={{ color: c.color }}>{c.label}</span>
                </div>
                <div className="text-[11px] text-zinc-500 mt-2 leading-relaxed">{r.notes}</div>
                <div className="text-[10px] text-zinc-600 mt-1 font-mono-data">eff {r.effective_date}</div>
              </Card>
            );
          })}
        </div>
      )}

      {tab === "Forecast" && (
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <label className="overline">District</label>
            <select value={district} onChange={(e) => setDistrict(e.target.value)} className="input-dark text-xs w-56" data-testid="forecast-district">
              <option value="">Punjab total</option>
              {(districts || []).filter((d) => d.district_id !== 1).map((d) => (
                <option key={d.district_id} value={d.district_id}>{d.district_name}</option>
              ))}
            </select>
          </div>
          <Card title="12-month demand forecast (KL)">
            <div className="h-80" data-testid="forecast-chart">
              <ResponsiveContainer>
                <ComposedChart data={forecast || []}>
                  <CartesianGrid stroke="#27272a" strokeDasharray="3 3" />
                  <XAxis dataKey="target_month" tick={{ fontSize: 10, fill: "#71717a" }} tickFormatter={(v) => v?.slice(0, 7)} />
                  <YAxis tick={{ fontSize: 10, fill: "#71717a" }} />
                  <Tooltip contentStyle={{ background: "#09090b", border: "1px solid #27272a", borderRadius: 2 }} />
                  <Area type="monotone" dataKey="upper_ci" fill="#C4F13522" stroke="none" />
                  <Area type="monotone" dataKey="lower_ci" fill="#09090b" stroke="none" />
                  <Line type="monotone" dataKey="predicted_volume" stroke="#C4F135" strokeWidth={2} dot={{ r: 3, fill: "#C4F135" }} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}

      {tab === "Products" && (
        <div className="border border-zinc-800 rounded-sm overflow-hidden">
          <table className="data-table" data-testid="molecule-products-table">
            <thead><tr><th>Product</th><th>Conc %</th><th>Formulation</th><th>Manufacturer</th><th>Price (₹)</th></tr></thead>
            <tbody>
              {data.products.map((p) => (
                <tr key={p.product_id}>
                  <td className="font-medium">{p.product_name}</td>
                  <td className="font-mono-data">{p.concentration_pct}</td>
                  <td className="font-mono-data">{p.formulation_type}</td>
                  <td className="text-zinc-400">{p.manufacturer}</td>
                  <td className="font-mono-data">{fmtNum(p.ndp_price_inr, { dp: 0 })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "Pests" && (
        <div className="grid grid-cols-3 gap-3">
          {data.applicable_pests.length === 0 && <div className="text-sm text-zinc-500">No mapped pests.</div>}
          {data.applicable_pests.map((p) => (
            <Card key={p.pest_id} title={p.pest_name}>
              <div className="overline">{p.pest_code}</div>
              <div className="text-xs text-zinc-400 mt-1">{p.description}</div>
              <div className="text-[11px] text-zinc-500 mt-2 font-mono-data">{p.affected_crops}</div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

function Card({ title, children }) {
  return (
    <div className="border border-zinc-800 bg-zinc-950/40 rounded-sm p-4">
      <div className="overline mb-2">{title}</div>
      {children}
    </div>
  );
}
function KV({ k, v }) {
  return (
    <div className="border-l border-zinc-800 pl-3">
      <div className="overline">{k}</div>
      <div className="font-mono-data text-sm">{v}</div>
    </div>
  );
}
function Flag({ label, color }) {
  return (
    <span className="text-[11px] px-2 py-1 rounded-sm border font-mono-data" style={{ color, borderColor: color + "55", background: color + "11" }}>
      {label}
    </span>
  );
}
