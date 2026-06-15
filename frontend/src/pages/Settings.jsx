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
