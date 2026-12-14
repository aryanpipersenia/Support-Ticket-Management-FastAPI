// Shared vocabulary that mirrors the backend enums (app/models/ticket.py and
// app/models/user.py). Keeping them in one place means the UI always speaks
// the exact same strings the API validates against.

export const ROLES = ["CUSTOMER", "AGENT", "ADMIN"];

export const STATUSES = [
  "OPEN",
  "IN_PROGRESS",
  "WAITING_FOR_CUSTOMER",
  "RESOLVED",
  "CLOSED",
];

export const PRIORITIES = ["LOW", "MEDIUM", "HIGH", "URGENT"];

export const CATEGORIES = [
  "GENERAL",
  "TECHNICAL",
  "BILLING",
  "ACCOUNT",
  "FEATURE_REQUEST",
  "OTHER",
];

// Human-friendly labels (the raw values are UPPER_SNAKE_CASE).
export const LABELS = {
  OPEN: "Open",
  IN_PROGRESS: "In progress",
  WAITING_FOR_CUSTOMER: "Waiting for customer",
  RESOLVED: "Resolved",
  CLOSED: "Closed",
  LOW: "Low",
  MEDIUM: "Medium",
  HIGH: "High",
  URGENT: "Urgent",
  GENERAL: "General",
  TECHNICAL: "Technical",
  BILLING: "Billing",
  ACCOUNT: "Account",
  FEATURE_REQUEST: "Feature request",
  OTHER: "Other",
  CUSTOMER: "Customer",
  AGENT: "Agent",
  ADMIN: "Admin",
};

export const label = (value) => LABELS[value] ?? value;

// Mirror of the backend workflow so the UI only offers legal transitions.
// See app/services/ticket_service.py (ALLOWED_TRANSITIONS / CUSTOMER_TRANSITIONS).
export const STAFF_TRANSITIONS = {
  OPEN: ["IN_PROGRESS", "WAITING_FOR_CUSTOMER", "RESOLVED", "CLOSED"],
  IN_PROGRESS: ["OPEN", "WAITING_FOR_CUSTOMER", "RESOLVED", "CLOSED"],
  WAITING_FOR_CUSTOMER: ["IN_PROGRESS", "RESOLVED", "CLOSED"],
  RESOLVED: ["CLOSED", "IN_PROGRESS", "OPEN"],
  CLOSED: ["OPEN", "IN_PROGRESS"],
};

export const CUSTOMER_TRANSITIONS = {
  RESOLVED: ["CLOSED"],
};

export function nextStatuses(role, currentStatus) {
  if (role === "CUSTOMER") return CUSTOMER_TRANSITIONS[currentStatus] ?? [];
  return STAFF_TRANSITIONS[currentStatus] ?? [];
}
