import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Map, { Popup, Marker } from "react-map-gl/maplibre";
import "maplibre-gl/dist/maplibre-gl.css";
import { api, fmtNum } from "@/lib/api";
import { PUNJAB_GEOJSON, PUNJAB_LABELS, PUNJAB_CENTER } from "@/lib/punjab";
import { BarChart, Bar, ResponsiveContainer, XAxis, YAxis, Tooltip, Cell } from "recharts";
import { X, MapTrifold, Bug, Stack, ArrowUpRight } from "@phosphor-icons/react";

const METRICS = [
  { key: "consumption", label: "Pesticide Consumption", icon: MapTrifold },
  { key: "pest_risk", label: "Pest Risk", icon: Bug },
  { key: "stock", label: "Stock Priority", icon: Stack },
];

const RISK_COLORS = { LOW: "#10B981", MODERATE: "#84cc16", HIGH: "#F59E0B", SEVERE: "#EF4444" };

export default function Dashboard() {
  const [metric, setMetric] = useState("consumption");
  const [selectedAi, setSelectedAi] = useState(1);
  const [hoverDistrict, setHoverDistrict] = useState(null);
  const [selectedDistrict, setSelectedDistrict] = useState(null);

  const { data: consMap } = useQuery({
    queryKey: ["consumption-map"],
    queryFn: async () => (await api.get("/consumption/map?metric=value")).data,
  });
  const { data: pestMap } = useQuery({
    queryKey: ["live-pest-risk-map"],
    queryFn: async () => (await api.get("/live/pest-risk/map")).data,
    refetchInterval: 1000 * 60 * 30,
  });
  const { data: stockMap } = useQuery({
    queryKey: ["stock-map", selectedAi],
    queryFn: async () => (await api.get(`/stock/priority-map?ai_id=${selectedAi}`)).data,
    enabled: metric === "stock",
  });
  const { data: molecules } = useQuery({
    queryKey: ["molecules"],
    queryFn: async () => (await api.get("/molecules")).data,
  });

  // Compute coloured geojson — assign a precomputed color per feature
  const colouredGeo = useMemo(() => {
    const source = metric === "consumption" ? consMap : metric === "pest_risk" ? pestMap : stockMap;
    const fc = JSON.parse(JSON.stringify(PUNJAB_GEOJSON));
    if (!source) return fc;
    const lookup = Object.fromEntries(source.map((r) => [r.district_id, r]));
    let max = 0;
    source.forEach((r) => {
      const v = metric === "consumption" ? r.value : metric === "pest_risk" ? r.risk_score : r.priority_score;
      if (v > max) max = v;
    });
    const consColors = ["#0a1f1f", "#0e7c7b", "#84cc16", "#c4f135", "#fde047"];
    const lerpStops = (t) => {
      const i = Math.min(consColors.length - 1, Math.floor(t * (consColors.length - 1)));
      return consColors[i];
    };
    fc.features.forEach((f) => {
      const r = lookup[f.properties.district_id];
      const v = r ? (metric === "consumption" ? r.value : metric === "pest_risk" ? r.risk_score : r.priority_score) : 0;
      const norm = max ? v / max : 0;
      f.properties.value = v;
      f.properties.norm = norm;
      if (metric === "pest_risk") {
        const lvl = r?.risk_level || "LOW";
        f.properties.level = lvl;
        f.properties.color = lvl === "SEVERE" ? "#EF4444" : lvl === "HIGH" ? "#F59E0B" : lvl === "MODERATE" ? "#84cc16" : "#10B981";
      } else if (metric === "stock") {
        const a = r?.action || "HOLD";
        f.properties.action = a;
        f.properties.color = a === "ACT_NOW" ? "#EF4444" : a === "MONITOR" ? "#F59E0B" : "#10B981";
      } else {
        f.properties.color = lerpStops(norm);
      }
    });
    return fc;
  }, [metric, consMap, pestMap, stockMap]);

  // Single, stable paint that reads precomputed per-feature color.
  const fillPaint = useMemo(
    () => ({
      "fill-color": ["coalesce", ["get", "color"], "#374151"],
      "fill-opacity": 0.78,
    }),
    []
  );

  // KPIs
  const totalMarket = (consMap || []).reduce((s, r) => s + r.value, 0);
  const moleculesCount = molecules?.length || 0;
  const districtsCount = (consMap || []).length;
  const topRisk = (pestMap || []).reduce((acc, r) => (r.risk_score > (acc?.risk_score ?? 0) ? r : acc), null);

  // Map handlers
  function onMapClick(e) {
    const feats = e.features || [];
    if (feats[0]) {
      setSelectedDistrict({
        id: feats[0].properties.district_id,
        name: feats[0].properties.district_name,
      });
    }
  }
  function onMouseMove(e) {
    const feats = e.features || [];
    if (feats[0]) {
      setHoverDistrict({
        lng: e.lngLat.lng,
        lat: e.lngLat.lat,
        name: feats[0].properties.district_name,
        value: feats[0].properties.value,
      });
    } else {
      setHoverDistrict(null);
    }
  }

  // Imperative MapLibre — add source/layer on load.
  const mapRef = useRef(null);
  const onMapLoad = (e) => {
    mapRef.current = e.target;
    addOrUpdateLayer(e.target, colouredGeo);
  };

  function addOrUpdateLayer(map, geo) {
    if (!map) return;
    try {
      if (map.getLayer("district-labels")) map.removeLayer("district-labels");
      if (map.getLayer("district-outline")) map.removeLayer("district-outline");
      if (map.getLayer("district-fill")) map.removeLayer("district-fill");
      if (map.getSource("districts")) map.removeSource("districts");
      if (map.getSource("district-labels")) map.removeSource("district-labels");
    } catch (_) {}
    map.addSource("districts", { type: "geojson", data: geo });
    map.addLayer({
      id: "district-fill",
      type: "fill",
      source: "districts",
      paint: { "fill-color": ["coalesce", ["get", "color"], "#374151"], "fill-opacity": 0.78 },
    });
    map.addLayer({
      id: "district-outline",
      type: "line",
      source: "districts",
      paint: { "line-color": "rgba(255,255,255,0.45)", "line-width": 1.2 },
    });
  }

  // Update on data changes
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (!map.isStyleLoaded()) return;
    addOrUpdateLayer(map, colouredGeo);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [colouredGeo]);

  return (
    <div className="relative w-full h-[calc(100vh-3.5rem)]">
      <Map
        initialViewState={{ longitude: PUNJAB_CENTER[0], latitude: PUNJAB_CENTER[1], zoom: 6.7 }}
        mapStyle={{
          version: 8,
          sources: {
            carto: {
              type: "raster",
              tiles: ["https://basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png"],
              tileSize: 256,
              attribution: "© CARTO © OpenStreetMap",
            },
          },
          layers: [{ id: "carto-base", type: "raster", source: "carto" }],
        }}
        interactiveLayerIds={["district-fill"]}
        onLoad={onMapLoad}
        onClick={onMapClick}
        onMouseMove={onMouseMove}
        cursor="pointer"
      >
        {hoverDistrict && (
          <Popup longitude={hoverDistrict.lng} latitude={hoverDistrict.lat} closeButton={false} closeOnClick={false} offset={10} anchor="bottom">
            <div className="font-display text-sm">{hoverDistrict.name}</div>
            <div className="text-[10px] text-zinc-400 font-mono-data uppercase tracking-wider mt-0.5">
              {metric === "consumption" ? `₹${((hoverDistrict.value || 0) / 100).toFixed(2)} Cr` : `Score ${Number(hoverDistrict.value ?? 0).toFixed(2)}`}
            </div>
          </Popup>
        )}

        {/* District name labels */}
        {PUNJAB_LABELS.features.map((lbl) => (
          <Marker
            key={lbl.properties.district_id}
            longitude={lbl.geometry.coordinates[0]}
            latitude={lbl.geometry.coordinates[1]}
            anchor="center"
          >
            <div
              className="pointer-events-none select-none text-[10px] font-display font-semibold tracking-wide text-zinc-100"
              style={{ textShadow: "0 0 6px rgba(0,0,0,0.95), 0 0 3px rgba(0,0,0,1)" }}
              data-testid={`map-label-${lbl.properties.district_id}`}
            >
              {lbl.properties.district_name.toUpperCase()}
            </div>
          </Marker>
        ))}
      </Map>

      {/* Top-left: title */}
      <div className="absolute top-4 left-4 glass px-4 py-3 rounded-sm max-w-md" data-testid="dashboard-title">
        <div className="overline">Punjab Pesticide Intelligence</div>
        <div className="font-display font-bold tracking-tight text-lg mt-0.5">Live operational map</div>
        <div className="text-[11px] text-zinc-500 mt-1" data-testid="dashboard-source-note">
          {metric === "pest_risk"
            ? "Live pest risk · Open-Meteo weather signal"
            : metric === "stock"
            ? "Stock priority · estimated · modeled from official DPPQS data"
            : "Consumption · estimated · modeled from official DPPQS data"}
        </div>
      </div>

      {/* Top-right: metric toggle */}
      <div className="absolute top-4 right-4 glass rounded-sm flex divide-x divide-zinc-800" data-testid="metric-toggle">
        {METRICS.map((m) => {
          const Icon = m.icon;
          const active = metric === m.key;
          return (
            <button
              key={m.key}
              onClick={() => setMetric(m.key)}
              data-testid={`metric-${m.key}`}
              className={`px-3 py-2 text-xs flex items-center gap-1.5 transition-all duration-200 ${
                active ? "text-[#C4F135] bg-zinc-900/60" : "text-zinc-400 hover:text-white"
              }`}
            >
              <Icon size={14} weight={active ? "fill" : "regular"} />
              {m.label}
            </button>
          );
        })}
      </div>

      {/* Stock metric needs molecule selector */}
      {metric === "stock" && (
        <div className="absolute top-20 right-4 glass px-3 py-2 rounded-sm" data-testid="stock-ai-selector">
          <label className="overline block mb-1">Molecule</label>
          <select
            value={selectedAi}
            onChange={(e) => setSelectedAi(Number(e.target.value))}
            className="input-dark text-xs py-1"
          >
            {(molecules || []).map((m) => (
              <option key={m.ai_id} value={m.ai_id}>{m.ai_name}</option>
            ))}
          </select>
        </div>
      )}

      {/* Bottom KPIs */}
      <div className="absolute bottom-4 left-4 right-4 grid grid-cols-4 gap-3" data-testid="kpi-row">
        <Kpi
          label="Total Punjab Market"
          value={`₹${(totalMarket / 100).toFixed(2)} Cr`}
          unit="crore INR · 2024"
          tone="primary"
        />
        <Kpi label="Molecules Tracked" value={moleculesCount} unit="active ingredients" />
        <Kpi label="Districts" value={districtsCount} unit="Punjab" />
        <Kpi
          label="Highest Pest Risk"
          value={topRisk?.district_name ?? "—"}
          unit={topRisk ? `${topRisk.risk_level} · ${topRisk.risk_score}/10` : "—"}
          tone={topRisk?.risk_level === "SEVERE" ? "red" : "amber"}
        />
      </div>

      {/* Legend */}
      <div className="absolute bottom-32 left-4 glass px-3 py-2 rounded-sm" data-testid="map-legend">
        <div className="overline mb-1">{METRICS.find((m) => m.key === metric).label}</div>
        {metric === "consumption" && (
          <div className="flex items-center gap-1 text-[10px] font-mono-data">
            <span>Low</span>
            <div className="w-24 h-2" style={{ background: "linear-gradient(90deg,#0a1f1f,#0e7c7b,#c4f135,#fde047)" }} />
            <span>High</span>
          </div>
        )}
        {metric === "pest_risk" && (
          <div className="flex items-center gap-2 text-[10px] font-mono-data">
            {Object.entries(RISK_COLORS).map(([k, c]) => (
              <span key={k} className="flex items-center gap-1">
                <span className="w-2.5 h-2.5" style={{ background: c }} /> {k}
              </span>
            ))}
          </div>
        )}
        {metric === "stock" && (
          <div className="flex items-center gap-2 text-[10px] font-mono-data">
            <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 bg-red-500" />ACT NOW</span>
            <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 bg-amber-500" />MONITOR</span>
            <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 bg-emerald-500" />HOLD</span>
          </div>
        )}
      </div>

      {/* District slide-in */}
      {selectedDistrict && <DistrictPanel district={selectedDistrict} onClose={() => setSelectedDistrict(null)} />}
    </div>
  );
}

function Kpi({ label, value, unit, tone }) {
  const valueColor =
    tone === "primary" ? "text-[#C4F135]" : tone === "red" ? "text-[#EF4444]" : tone === "amber" ? "text-[#F59E0B]" : "text-white";
  return (
    <div className="glass px-4 py-3 rounded-sm" data-testid={`kpi-${label.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
      <div className="overline">{label}</div>
      <div className={`font-mono-data text-2xl font-semibold mt-1 ${valueColor}`}>{value}</div>
      <div className="text-[11px] text-zinc-500 mt-0.5">{unit}</div>
    </div>
  );
}

function DistrictPanel({ district, onClose }) {
  const { data: top } = useQuery({
    queryKey: ["district-top", district.id],
    queryFn: async () => (await api.get(`/districts/${district.id}/top-molecules?limit=5`)).data,
  });
  const { data: risks } = useQuery({
    queryKey: ["district-risks", district.id],
    queryFn: async () => (await api.get(`/pest-risk?district_id=${district.id}&weeks=4`)).data,
  });
  const { data: pests } = useQuery({
    queryKey: ["pests"],
    queryFn: async () => (await api.get("/pests")).data,
  });

  // Top risk per pest
  const topPestRisk = useMemo(() => {
    if (!risks || !pests) return [];
    const map = {};
    risks.forEach((r) => {
      const cur = map[r.pest_id];
      if (!cur || r.risk_score > cur.risk_score) map[r.pest_id] = r;
    });
    const pmap = Object.fromEntries(pests.map((p) => [p.pest_id, p]));
    return Object.values(map)
      .sort((a, b) => b.risk_score - a.risk_score)
      .slice(0, 4)
      .map((r) => ({ ...r, pest_name: pmap[r.pest_id]?.pest_name || "Unknown" }));
  }, [risks, pests]);

  return (
    <div
      className="absolute top-0 right-0 h-full w-[400px] glass border-l border-zinc-800 p-5 overflow-auto animate-slide-in-right z-40"
      data-testid="district-panel"
    >
      <div className="flex items-center justify-between mb-1">
        <div className="overline">District</div>
        <button onClick={onClose} className="text-zinc-400 hover:text-white" data-testid="district-panel-close">
          <X size={18} />
        </button>
      </div>
      <div className="font-display font-bold tracking-tight text-2xl mb-4">{district.name}</div>

      <div className="overline mb-2">Top molecules (by value · ₹ crore)</div>
      <div className="h-48" data-testid="district-top-chart">
        <ResponsiveContainer>
          <BarChart data={(top || []).map((t) => ({ name: t.ai_name, value: Number((t.total_value / 100).toFixed(2)) }))} layout="vertical">
            <XAxis type="number" stroke="#71717a" tick={{ fontSize: 10 }} />
            <YAxis type="category" dataKey="name" width={110} stroke="#a1a1aa" tick={{ fontSize: 11 }} />
            <Tooltip contentStyle={{ background: "#09090b", border: "1px solid #27272a", borderRadius: 2, fontSize: 12 }} />
            <Bar dataKey="value" fill="#C4F135" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="overline mt-4 mb-2">Top pest risks (4 weeks)</div>
      <div className="space-y-1.5" data-testid="district-pest-risks">
        {topPestRisk.map((r) => (
          <div key={r.pest_id} className="flex items-center justify-between text-sm">
            <span>{r.pest_name}</span>
            <span className="flex items-center gap-2 font-mono-data text-xs">
              <span className="w-2 h-2 rounded-full" style={{ background: RISK_COLORS[r.risk_level], boxShadow: `0 0 6px ${RISK_COLORS[r.risk_level]}` }} />
              <span style={{ color: RISK_COLORS[r.risk_level] }}>{r.risk_level}</span>
              <span className="text-zinc-500">{Number(r.risk_score).toFixed(1)}/10</span>
            </span>
          </div>
        ))}
        {topPestRisk.length === 0 && <div className="text-xs text-zinc-500">No risk data.</div>}
      </div>

      <div className="mt-6 text-xs text-zinc-500">
        <a
          href={`/molecules`}
          className="inline-flex items-center gap-1 text-[#C4F135] hover:underline"
          data-testid="district-explore-link"
        >
          Explore molecules <ArrowUpRight size={12} />
        </a>
      </div>
    </div>
  );
}
