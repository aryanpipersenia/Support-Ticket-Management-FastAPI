import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { ticketsApi } from "../api/endpoints";
import { extractError } from "../api/client";
import { ErrorAlert, Field } from "../components/ui";
import { CATEGORIES, PRIORITIES, label } from "../constants";

export default function NewTicketPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: "",
    description: "",
    category: "GENERAL",
    priority: "MEDIUM",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const update = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const ticket = await ticketsApi.create({
        title: form.title.trim(),
        description: form.description.trim(),
        category: form.category,
        priority: form.priority,
      });
      navigate(`/tickets/${ticket.id}`, { replace: true });
    } catch (err) {
      setError(extractError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page page-narrow">
      <header className="page-header">
        <div>
          <h1>New ticket</h1>
          <p className="muted">Describe your issue and we will get back to you.</p>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      <form className="panel" onSubmit={handleSubmit}>
        <Field label="Title" hint="Between 3 and 200 characters.">
          <input
            type="text"
            value={form.title}
            onChange={(e) => update("title", e.target.value)}
            placeholder="Short summary of the issue"
            minLength={3}
            maxLength={200}
            required
          />
        </Field>

        <Field label="Description" hint="Between 10 and 5000 characters.">
          <textarea
            rows={7}
            value={form.description}
            onChange={(e) => update("description", e.target.value)}
            placeholder="Give us as much detail as you can…"
            minLength={10}
            maxLength={5000}
            required
          />
        </Field>

        <div className="form-row">
          <Field label="Category">
            <select value={form.category} onChange={(e) => update("category", e.target.value)}>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {label(c)}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Priority">
            <select value={form.priority} onChange={(e) => update("priority", e.target.value)}>
              {PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {label(p)}
                </option>
              ))}
            </select>
          </Field>
        </div>

        <div className="form-actions">
          <button type="button" className="btn btn-ghost" onClick={() => navigate(-1)}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Creating…" : "Create ticket"}
          </button>
        </div>
      </form>
    </div>
  );
}
