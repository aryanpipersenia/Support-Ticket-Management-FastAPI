import { api } from "./client";

// Thin, typed-by-convention wrappers around every endpoint the UI needs.
// Each function returns the parsed response body directly.

export const authApi = {
  register: (data) => api.post("/auth/register", data).then((r) => r.data),
  login: (email, password) =>
    api.post("/auth/login", { email, password }).then((r) => r.data),
  me: () => api.get("/auth/me").then((r) => r.data),
  logout: () => api.post("/auth/logout").then((r) => r.data),
};

export const usersApi = {
  list: (params) => api.get("/users", { params }).then((r) => r.data),
  agents: (onlyActive = true) =>
    api.get("/users/agents", { params: { only_active: onlyActive } }).then((r) => r.data),
  get: (id) => api.get(`/users/${id}`).then((r) => r.data),
  updateRole: (id, role) =>
    api.patch(`/users/${id}/role`, { role }).then((r) => r.data),
  updateStatus: (id, isActive) =>
    api.patch(`/users/${id}/status`, { is_active: isActive }).then((r) => r.data),
};

export const ticketsApi = {
  list: (params) => api.get("/tickets", { params }).then((r) => r.data),
  get: (id) => api.get(`/tickets/${id}`).then((r) => r.data),
  create: (data) => api.post("/tickets", data).then((r) => r.data),
  update: (id, data) => api.patch(`/tickets/${id}`, data).then((r) => r.data),
  changeStatus: (id, status) =>
    api.patch(`/tickets/${id}/status`, { status }).then((r) => r.data),
  assign: (id, agentId) =>
    api.patch(`/tickets/${id}/assign`, { agent_id: agentId }).then((r) => r.data),
  remove: (id) => api.delete(`/tickets/${id}`).then((r) => r.data),
};

export const commentsApi = {
  list: (ticketId, params) =>
    api.get(`/tickets/${ticketId}/comments`, { params }).then((r) => r.data),
  create: (ticketId, content) =>
    api.post(`/tickets/${ticketId}/comments`, { content }).then((r) => r.data),
};

export const dashboardApi = {
  admin: () => api.get("/dashboard/admin").then((r) => r.data),
  agent: () => api.get("/dashboard/agent").then((r) => r.data),
  customer: () => api.get("/dashboard/customer").then((r) => r.data),
};
