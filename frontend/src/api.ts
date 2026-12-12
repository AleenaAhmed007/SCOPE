import axios from "axios";
import { sampleApi, usingSampleData } from "./sampleApi";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || (usingSampleData ? "" : "http://127.0.0.1:8000"),
});

// Surface the backend's own error text (FastAPI `detail`) instead of axios'
// generic "Request failed with status code 404". Requests that never got a
// response keep their network message so the UI can tell "offline" apart.
api.interceptors.response.use(undefined, (error) => {
  const detail = error?.response?.data?.detail;
  if (detail) {
    error.message = typeof detail === "string" ? detail : JSON.stringify(detail);
  }
  return Promise.reject(error);
});

export const getDashboard = () =>
  usingSampleData ? sampleApi.dashboard() : api.get("/api/v1/dashboard").then((r) => r.data);
export const getOrders = (limit = 50) =>
  usingSampleData ? sampleApi.orders(limit) : api.get(`/api/v1/orders?limit=${limit}`).then((r) => r.data);
export const getOrder = (id: number) =>
  usingSampleData ? sampleApi.order(id) : api.get(`/api/v1/orders/${id}`).then((r) => r.data);
export const predictLate = (order_id: number) =>
  usingSampleData
    ? sampleApi.predictLate(order_id)
    : api.post("/api/v1/predictions/late-delivery", { order_id }).then((r) => r.data);
export const predictDuration = (order_id: number) =>
  usingSampleData
    ? sampleApi.predictDuration(order_id)
    : api.post("/api/v1/predictions/delivery-duration", { order_id }).then((r) => r.data);
export const predictInventoryStockout = (order_id: number) =>
  usingSampleData
    ? sampleApi.predictInventoryStockout(order_id)
    : api.post("/api/v1/predictions/inventory-stockout", { order_id }).then((r) => r.data);
export const getAnomaly = (order_id: number) =>
  usingSampleData
    ? sampleApi.anomaly(order_id)
    : api.get(`/api/v1/predictions/anomaly/${order_id}`).then((r) => r.data);
export const getVendors = () =>
  usingSampleData ? sampleApi.vendors() : api.get("/api/v1/vendors").then((r) => r.data);
export const getVendorSegments = () =>
  usingSampleData
    ? sampleApi.vendorSegments()
    : api.get("/api/v1/vendors/segments").then((r) => r.data);
export const ragQuery = (query: string) =>
  usingSampleData ? sampleApi.ragQuery(query) : api.post("/api/v1/rag/query", { query }).then((r) => r.data);
export const uploadDocument = (file: File) => {
  if (usingSampleData) return sampleApi.uploadDocument(file);
  const body = new FormData();
  body.append("file", file);
  return api.post("/api/v1/rag/upload", body).then((r) => r.data);
};
export const runInvestigation = (query: string, order_id?: number) =>
  usingSampleData
    ? sampleApi.runInvestigation(query, order_id)
    : api.post("/api/v1/investigations/run", { query, order_id }).then((r) => r.data);
export const getEvidence = () =>
  usingSampleData ? sampleApi.evidence() : api.get("/api/v1/evidence").then((r) => r.data);
export const getShap = () =>
  usingSampleData
    ? sampleApi.shap()
    : api.get("/api/v1/explainability/shap/summary").then((r) => r.data);

/** Health used by the nav indicator. */
export const getHealth = () =>
  usingSampleData ? sampleApi.health() : api.get("/health", { timeout: 4000 }).then((r) => r.data);

export default api;
