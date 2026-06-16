import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";

export default function Settings() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [reseeding, setReseeding] = useState(false);

  const { data: counts, refetch } = useQuery({
    queryKey: ["admin-counts"],
    queryFn: async () => (await api.get("/admin/counts")).data,
    enabled: isAdmin,
  });

  const { data: model } = useQuery({
    queryKey: ["model-forecast"],
    queryFn: async () => (await api.get("/model/forecast")).data,
  });

  async function reseed() {
    if (!window.confirm("Reseed demo data? This will replace all reference + market data (users are preserved).")) return;
    setReseeding(true);
    try {
      await api.post("/admin/reseed");
      await refetch();
    } finally {
      setReseeding(false);
    }
  }

  return (
    <div className="p-8 max-w-3xl" data-testid="settings-page">
      <div className="mb-6">
        <div className="overline">Settings</div>
        <h1 className="font-display font-bold tracking-tight text-3xl">Your account</h1>
      </div>

      <div className="border border-zinc-800 rounded-sm p-4 mb-6" data-testid="profile-card">
        <div className="overline mb-3">Profile</div>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <Field label="Full name" value={user?.full_name} />
          <Field label="Email" value={user?.email} />
          <Field label="Company" value={user?.company || "—"} />
          <Field label="Role" value={user?.role} />
        </div>
      </div>

      {model?.forecast && (
        <div className="border border-zinc-800 rounded-sm p-4 mb-6" data-testid="model-card">
          <div className="overline mb-1">Forecast model</div>
          <div className="text-sm text-zinc-400 mb-3">
            Validated demand model on official Govt. of India (DPPQS) data + ICAR dose rates.
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
            <div className="border border-zinc-800 rounded-sm px-3 py-2" data-testid="model-forecast-mt">
              <div className="overline">Punjab {model.forecast.forecast_year}</div>
              <div className="font-mono-data text-lg text-[#C4F135]">{model.forecast.forecast_mt?.toLocaleString()} MT</div>
              <div className="text-[10px] text-zinc-500">validated forecast</div>
            </div>
            <div className="border border-zinc-800 rounded-sm px-3 py-2" data-testid="model-range">
              <div className="overline">Range</div>
              <div className="font-mono-data text-sm">{model.forecast.lower?.toLocaleString()}–{model.forecast.upper?.toLocaleString()}</div>
              <div className="text-[10px] text-zinc-500">MT (80% band)</div>
            </div>
            <div className="border border-zinc-800 rounded-sm px-3 py-2" data-testid="model-accuracy">
              <div className="overline">Major-state error</div>
              <div className="font-mono-data text-lg text-emerald-400">~{model.validation?.major_states?.median_error_pct}%</div>
              <div className="text-[10px] text-zinc-500">high confidence (incl. Punjab)</div>
            </div>
            <div className="border border-zinc-800 rounded-sm px-3 py-2" data-testid="model-small-error">
              <div className="overline">Small-state error</div>
              <div className="font-mono-data text-lg text-amber-400">~{model.validation?.small_states?.median_error_pct}%</div>
              <div className="text-[10px] text-zinc-500">flagged low-confidence</div>
            </div>
          </div>
          <div className="text-[11px] text-zinc-600 font-mono-data mt-3">
            District &amp; molecule figures are estimates · modeled from official DPPQS data. Combination recommendations are agronomic decision-support (IRAC/CIBRC). Seasonal timing is a crop-calendar pattern.
          </div>
        </div>
      )}

      {isAdmin && (
        <div className="border border-zinc-800 rounded-sm p-4" data-testid="admin-data-card">
          <div className="flex items-center justify-between mb-3">
            <div>
              <div className="overline">Data</div>
              <div className="text-sm text-zinc-400">Database record counts and reseed control.</div>
            </div>
            <button onClick={reseed} disabled={reseeding} className="btn-primary text-xs" data-testid="reseed-btn">
              {reseeding ? "Reseeding…" : "Reseed demo data"}
            </button>
          </div>
          <div className="grid grid-cols-3 gap-2 text-sm">
            {counts &&
              Object.entries(counts).map(([k, v]) => (
                <div key={k} className="border border-zinc-800 rounded-sm px-3 py-2" data-testid={`count-${k}`}>
                  <div className="overline">{k}</div>
                  <div className="font-mono-data text-lg">{v}</div>
                </div>
              ))}
          </div>
        </div>
      )}
    </div>
  );
}

function Field({ label, value }) {
  return (
    <div className="border-l border-zinc-800 pl-3">
      <div className="overline">{label}</div>
      <div className="font-mono-data text-sm mt-0.5">{value}</div>
    </div>
  );
}
