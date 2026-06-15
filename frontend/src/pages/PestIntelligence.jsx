import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Warning, Bug, Leaf, Thermometer, Drop, CloudRain, Plant } from "@phosphor-icons/react";

const RISK_COLORS = { LOW: "#10B981", MODERATE: "#84cc16", HIGH: "#F59E0B", SEVERE: "#EF4444" };

function WeatherStat({ icon: Icon, label, value, unit }) {
  return (
    <div className="border border-zinc-800 rounded-sm p-3" data-testid={`weather-stat-${label.toLowerCase().replace(/\s+/g, "-")}`}>
      <div className="flex items-center gap-1.5 text-zinc-400">
        <Icon size={14} weight="duotone" className="text-[#C4F135]" />
        <span className="overline">{label}</span>
      </div>
      <div className="font-mono-data text-xl mt-1">
        {value ?? "—"}<span className="text-xs text-zinc-500 ml-1">{unit}</span>
      </div>
    </div>
  );
}

export default function PestIntelligence() {
  const [district, setDistrict] = useState("Sangrur");

  const { data: districts = [] } = useQuery({
    queryKey: ["model-districts"],
    queryFn: async () => (await api.get("/model/districts")).data,
  });

  const { data: risk, isLoading } = useQuery({
    queryKey: ["live-pest-risk", district],
    queryFn: async () => (await api.get(`/live/pest-risk/${encodeURIComponent(district)}`)).data,
    refetchInterval: 1000 * 60 * 30,
  });

  const signals = risk?.signals || [];
  const weather = risk?.weather || {};
  const topSevere = signals.find((s) => s.risk_score >= 7.5);

  return (
    <div className="p-8" data-testid="pest-intelligence-page">
      <div className="mb-6 flex items-start justify-between gap-4 flex-wrap">
        <div>
          <div className="overline flex items-center gap-2"><Bug size={12} /> Core output 2 · Live</div>
          <h1 className="font-display font-bold tracking-tight text-3xl">Pest Intelligence</h1>
          <p className="text-zinc-500 text-sm mt-1">
            Live weather-driven pest pressure with ESG-aware molecule recommendations.
            <span className="text-zinc-600"> Signal, not a consumption forecast.</span>
          </p>
        </div>
        <div>
          <label className="overline block mb-1">District</label>
          <select
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="input-dark text-sm min-w-[200px]"
            data-testid="pest-district"
          >
            {districts.map((d) => (
              <option key={d.district} value={d.district_title}>{d.district_title}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Current weather readout */}
      <div className="overline mb-2 flex items-center gap-2"><Thermometer size={12} /> Current weather · Open-Meteo (recent 7 days)</div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6" data-testid="weather-readout">
        <WeatherStat icon={Thermometer} label="Avg Temp" value={weather.temp_avg} unit="°C" />
        <WeatherStat icon={Drop} label="Humidity" value={weather.humidity_avg} unit="% RH" />
        <WeatherStat icon={CloudRain} label="Rain 7d" value={weather.rain_7d_mm} unit="mm" />
        <WeatherStat icon={Plant} label="Soil Moist" value={weather.soil_moisture} unit="m³/m³" />
      </div>

      {topSevere && (
        <div
          className="border rounded-sm p-3 mb-6 flex items-center gap-3 bg-red-950/30"
          style={{ borderColor: RISK_COLORS.SEVERE + "66" }}
          data-testid="pest-alert"
        >
          <Warning size={20} color={RISK_COLORS.SEVERE} />
          <div>
            <div className="font-medium" style={{ color: RISK_COLORS.SEVERE }}>
              {topSevere.pest} pressure SEVERE in {risk?.district_title} — {topSevere.risk_score}/10 right now
            </div>
            <div className="text-xs text-zinc-400">
              Pre-position stock: {topSevere.recommended_molecules.slice(0, 3).join(", ")}.
            </div>
          </div>
        </div>
      )}

      <div className="overline mb-2 flex items-center gap-2"><Leaf size={12} /> Live pest risk · {risk?.district_title || district}</div>
      {isLoading && <div className="text-sm text-zinc-500">Fetching live weather…</div>}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3" data-testid="pest-risk-live">
        {signals.map((s, i) => {
          const c = RISK_COLORS[s.risk_level];
          return (
            <div
              key={s.pest}
              className={`border border-zinc-800 rounded-sm p-4 ${i === 0 ? "ring-1 ring-[#C4F135]/40" : ""}`}
              data-testid={`pest-card-${s.pest.toLowerCase().replace(/\s+/g, "-")}`}
            >
              <div className="flex items-center justify-between mb-2">
                <div className="font-display font-bold tracking-tight text-lg">{s.pest}</div>
                <span
                  className="text-[10px] font-mono-data px-2 py-0.5 rounded-sm border"
                  style={{ color: c, borderColor: c + "66", background: c + "11" }}
                >
                  {s.risk_level}
                </span>
              </div>
              <div className="flex items-end gap-2 mb-1">
                <span className="font-mono-data text-3xl" style={{ color: c }}>{s.risk_score}</span>
                <span className="text-zinc-500 text-sm mb-1">/ 10</span>
              </div>
              <div className="h-1.5 bg-zinc-800 rounded-full overflow-hidden mb-3">
                <div className="h-full rounded-full" style={{ width: `${s.risk_score * 10}%`, background: c, boxShadow: `0 0 8px ${c}` }} />
              </div>
              <div className="overline mb-1">Recommended molecules</div>
              <div className="flex flex-wrap gap-1 mb-2">
                {s.recommended_molecules.map((m) => (
                  <span key={m} className="text-[11px] px-2 py-0.5 border border-zinc-800 rounded-sm text-zinc-300">{m}</span>
                ))}
              </div>
              <div className="text-[11px] text-zinc-500">
                Crops at risk: {s.affected_crops.join(", ")}
              </div>
            </div>
          );
        })}
        {!isLoading && signals.length === 0 && (
          <div className="text-sm text-zinc-500">No live signal available for this district right now.</div>
        )}
      </div>

      <div className="mt-6 text-[11px] text-zinc-600 font-mono-data" data-testid="pest-honesty-note">
        Disease-triangle rules engine (weather × crop-stage × month) on live Open-Meteo data. A pest-risk signal — not a learned consumption forecast.
      </div>
    </div>
  );
}
