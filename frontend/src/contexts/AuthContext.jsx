import { createContext, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";

const AuthCtx = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined); // undefined = loading, null = anon, obj = logged in
  const [error, setError] = useState(null);

  useEffect(() => {
    const token = localStorage.getItem("agro_token");
    if (!token) {
      setUser(null);
      return;
    }
    api
      .get("/auth/me")
      .then((r) => setUser(r.data))
      .catch(() => {
        localStorage.removeItem("agro_token");
        setUser(null);
      });
  }, []);

  const login = async (email, password) => {
    setError(null);
    const r = await api.post("/auth/login", { email, password });
    localStorage.setItem("agro_token", r.data.access_token);
    localStorage.setItem("agro_user", JSON.stringify(r.data.user));
    setUser(r.data.user);
    return r.data.user;
  };

  const register = async (email, password, full_name, company) => {
    setError(null);
    const r = await api.post("/auth/register", { email, password, full_name, company });
    localStorage.setItem("agro_token", r.data.access_token);
    localStorage.setItem("agro_user", JSON.stringify(r.data.user));
    setUser(r.data.user);
    return r.data.user;
  };

  const logout = () => {
    localStorage.removeItem("agro_token");
    localStorage.removeItem("agro_user");
    setUser(null);
    window.location.href = "/login";
  };

  return (
    <AuthCtx.Provider value={{ user, login, register, logout, error, setError }}>
      {children}
    </AuthCtx.Provider>
  );
}

export const useAuth = () => useContext(AuthCtx);
