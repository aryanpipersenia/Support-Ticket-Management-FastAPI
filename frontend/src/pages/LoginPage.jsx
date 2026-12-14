import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { ErrorAlert, Field } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { extractError } from "../api/client";

// Demo accounts created by scripts/seed_data.py (password: Passw0rd123).
const DEMO_ACCOUNTS = [
  { role: "Admin", email: "admin@supportdesk.example.com" },
  { role: "Agent", email: "agent1@supportdesk.example.com" },
  { role: "Customer", email: "customer1@supportdesk.example.com" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const redirectTo = location.state?.from?.pathname ?? "/";

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(extractError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (account) => {
    setEmail(account.email);
    setPassword("Passw0rd123");
    setError("");
  };

  return (
    <div className="auth-screen">
      <div className="auth-card">
        <div className="auth-header">
          <span className="brand-mark brand-mark-lg">SD</span>
          <h1>SupportDesk</h1>
          <p>Sign in to manage your support tickets</p>
        </div>

        <ErrorAlert message={error} onDismiss={() => setError("")} />

        <form onSubmit={handleSubmit} className="auth-form">
          <Field label="Email">
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </Field>
          <Field label="Password">
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              autoComplete="current-password"
              required
            />
          </Field>
          <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
            {submitting ? "Signing in…" : "Sign in"}
          </button>
        </form>

        <div className="demo-accounts">
          <p className="demo-title">Demo accounts (password: Passw0rd123)</p>
          <div className="demo-buttons">
            {DEMO_ACCOUNTS.map((account) => (
              <button
                key={account.email}
                type="button"
                className="btn btn-chip"
                onClick={() => fillDemo(account)}
              >
                {account.role}
              </button>
            ))}
          </div>
        </div>

        <p className="auth-switch">
          Need an account? <Link to="/register">Create one</Link>
        </p>
      </div>
    </div>
  );
}
