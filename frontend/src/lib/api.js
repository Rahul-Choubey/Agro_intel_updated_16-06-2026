import axios from "axios";

const BASE = process.env.REACT_APP_BACKEND_URL;
export const API_BASE = `${BASE}/api/v1`;

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

api.interceptors.request.use((cfg) => {
  const token = localStorage.getItem("agro_token");
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});

api.interceptors.response.use(
  (r) => r,
  (e) => {
    if (e?.response?.status === 401 && !window.location.pathname.startsWith("/login")) {
      localStorage.removeItem("agro_token");
      localStorage.removeItem("agro_user");
      window.location.href = "/login";
    }
    return Promise.reject(e);
  }
);

export function formatErr(detail) {
  if (detail == null) return "Something went wrong";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((e) => (e && e.msg) || JSON.stringify(e)).join(" ");
  if (detail.msg) return detail.msg;
  return String(detail);
}

export function fmtNum(n, opts = {}) {
  if (n == null || isNaN(n)) return "—";
  const v = Number(n);
  if (Math.abs(v) >= 1_00_00_000) return (v / 1_00_00_000).toFixed(2) + " Cr";
  if (Math.abs(v) >= 1_00_000) return (v / 1_00_000).toFixed(2) + " L";
  if (Math.abs(v) >= 1_000) return (v / 1_000).toFixed(1) + "k";
  return v.toFixed(opts.dp ?? 1);
}
