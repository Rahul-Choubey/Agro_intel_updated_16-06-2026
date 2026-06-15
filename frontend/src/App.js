import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import AppShell from "@/components/AppShell";
import Login from "@/pages/Login";
import Register from "@/pages/Register";
import Dashboard from "@/pages/Dashboard";
import Molecules from "@/pages/Molecules";
import MoleculeDetail from "@/pages/MoleculeDetail";
import ESGChecker from "@/pages/ESGChecker";
import PestIntelligence from "@/pages/PestIntelligence";
import StockPlacement from "@/pages/StockPlacement";
import Settings from "@/pages/Settings";

function PrivateRoutes() {
  const { user } = useAuth();
  if (user === undefined) {
    return <div className="min-h-screen flex items-center justify-center text-zinc-500 font-mono-data text-sm">Loading…</div>;
  }
  if (user === null) return <Navigate to="/login" replace />;
  return <AppShell />;
}

function PublicOnly({ children }) {
  const { user } = useAuth();
  if (user) return <Navigate to="/dashboard" replace />;
  return children;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<PublicOnly><Login /></PublicOnly>} />
          <Route path="/register" element={<PublicOnly><Register /></PublicOnly>} />
          <Route element={<PrivateRoutes />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/molecules" element={<Molecules />} />
            <Route path="/molecules/:id" element={<MoleculeDetail />} />
            <Route path="/esg" element={<ESGChecker />} />
            <Route path="/pest-intelligence" element={<PestIntelligence />} />
            <Route path="/stock" element={<StockPlacement />} />
            <Route path="/settings" element={<Settings />} />
          </Route>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
