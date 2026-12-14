import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { commentsApi, ticketsApi, usersApi } from "../api/endpoints";
import { extractError } from "../api/client";
import { Badge, ErrorAlert, Spinner, Field } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { CATEGORIES, PRIORITIES, label, nextStatuses } from "../constants";
import { formatDate } from "../utils/format";

function CommentList({ comments, currentUserId }) {
  if (comments.length === 0) {
    return <p className="muted">No comments yet. Start the conversation below.</p>;
  }
  return (
    <ul className="comment-list">
      {comments.map((comment) => {
        const isMine = comment.author.id === currentUserId;
        return (
          <li key={comment.id} className={`comment${isMine ? " comment-mine" : ""}`}>
            <div className="comment-head">
              <strong>{comment.author.full_name}</strong>
              <span className="comment-meta">
                {label(comment.author.role)} · {formatDate(comment.created_at)}
              </span>
            </div>
            <p className="comment-body">{comment.content}</p>
          </li>
        );
      })}
    </ul>
  );
}

export default function TicketDetailPage() {
  const { ticketId } = useParams();
  const { user, role } = useAuth();
  const navigate = useNavigate();

  const [ticket, setTicket] = useState(null);
  const [comments, setComments] = useState([]);
  const [agents, setAgents] = useState([]);
  const [form, setForm] = useState({ title: "", description: "", category: "", priority: "" });
  const [commentText, setCommentText] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const loadTicket = useCallback(async () => {
    const data = await ticketsApi.get(ticketId);
    setTicket(data);
    setForm({
      title: data.title,
      description: data.description,
      category: data.category,
      priority: data.priority,
    });
    return data;
  }, [ticketId]);

  const loadComments = useCallback(async () => {
    const data = await commentsApi.list(ticketId, { page: 1, size: 100 });
    setComments(data.items);
  }, [ticketId]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    Promise.all([loadTicket(), loadComments()])
      .catch((err) => {
        if (active) setError(extractError(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [loadTicket, loadComments]);

  useEffect(() => {
    if (role !== "ADMIN") return;
    usersApi.agents(true).then(setAgents).catch(() => setAgents([]));
  }, [role]);

  const run = async (action, successMessage) => {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await action();
      if (successMessage) setNotice(successMessage);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <div className="page"><Spinner /></div>;
  if (error && !ticket) return <div className="page"><ErrorAlert message={error} /></div>;
  if (!ticket) return null;

  // --- Permission checks (mirror the backend's service-layer rules) -------
  const isOwner = ticket.customer_id === user.id;
  const canEditAll = role === "ADMIN" || (role === "CUSTOMER" && isOwner && ticket.status === "OPEN");
  const canEditPriorityCategory = role === "AGENT" || canEditAll;
  const canEditTitle = canEditAll;
  const canChangeStatus = nextStatuses(role, ticket.status).length > 0;
  const canAssign = role === "ADMIN";
  const canDelete =
    role === "ADMIN" || (role === "CUSTOMER" && isOwner && ["OPEN", "CLOSED"].includes(ticket.status));
  const hasEditableFields = canEditTitle || canEditPriorityCategory;

  const saveFields = () =>
    run(async () => {
      const payload = {};
      if (canEditTitle && form.title !== ticket.title) payload.title = form.title.trim();
      if (canEditTitle && form.description !== ticket.description)
        payload.description = form.description.trim();
      if (canEditPriorityCategory && form.category !== ticket.category) payload.category = form.category;
      if (canEditPriorityCategory && form.priority !== ticket.priority) payload.priority = form.priority;
      if (Object.keys(payload).length === 0) {
        setNotice("Nothing to update.");
        return;
      }
      await ticketsApi.update(ticket.id, payload);
      await loadTicket();
    }, "Ticket updated.");

  const changeStatus = (status) =>
    run(async () => {
      await ticketsApi.changeStatus(ticket.id, status);
      await loadTicket();
    }, `Status changed to ${label(status)}.`);

  const assignTo = (value) =>
    run(async () => {
      await ticketsApi.assign(ticket.id, value === "" ? null : Number(value));
      await loadTicket();
    }, "Assignment updated.");

  const removeTicket = () =>
    run(async () => {
      await ticketsApi.remove(ticket.id);
      navigate("/tickets", { replace: true });
    });

  const addComment = (event) => {
    event.preventDefault();
    const content = commentText.trim();
    if (!content) return;
    run(async () => {
      await commentsApi.create(ticket.id, content);
      setCommentText("");
      await loadComments();
    }, "Comment added.");
  };

  return (
    <div className="page">
      <div className="breadcrumb">
        <Link to="/tickets" className="link">← Back to tickets</Link>
      </div>

      <header className="page-header">
        <div>
          <h1>
            <span className="muted">#{ticket.id}</span> {ticket.title}
          </h1>
          <div className="ticket-badges">
            <Badge value={ticket.status} kind="status" />
            <Badge value={ticket.priority} kind="priority" />
            <Badge value={ticket.category} kind="category" />
          </div>
        </div>
        {canDelete && (
          <button
            type="button"
            className="btn btn-danger"
            disabled={busy}
            onClick={() => {
              if (window.confirm("Delete this ticket? This cannot be undone.")) removeTicket();
            }}
          >
            Delete
          </button>
        )}
      </header>

      <ErrorAlert message={error} onDismiss={() => setError("")} />
      {notice && (
        <div className="alert alert-success">
          <span>{notice}</span>
          <button type="button" className="alert-close" onClick={() => setNotice("")}>
            ×
          </button>
        </div>
      )}

      <div className="detail-grid">
        <div className="detail-main">
          {hasEditableFields && (
            <div className="panel">
              <h3 className="panel-title">Details</h3>
              {canEditTitle ? (
                <>
                  <Field label="Title">
                    <input
                      type="text"
                      value={form.title}
                      onChange={(e) => setForm({ ...form, title: e.target.value })}
                      maxLength={200}
                    />
                  </Field>
                  <Field label="Description">
                    <textarea
                      rows={5}
                      value={form.description}
                      onChange={(e) => setForm({ ...form, description: e.target.value })}
                      maxLength={5000}
                    />
                  </Field>
                </>
              ) : (
                <p className="ticket-description">{ticket.description}</p>
              )}
              <div className="form-row">
                <Field label="Category">
                  <select
                    value={form.category}
                    disabled={!canEditPriorityCategory}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {label(c)}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="Priority">
                  <select
                    value={form.priority}
                    disabled={!canEditPriorityCategory}
                    onChange={(e) => setForm({ ...form, priority: e.target.value })}
                  >
                    {PRIORITIES.map((p) => (
                      <option key={p} value={p}>
                        {label(p)}
                      </option>
                    ))}
                  </select>
                </Field>
              </div>
              <div className="form-actions">
                <button type="button" className="btn btn-primary" disabled={busy} onClick={saveFields}>
                  Save changes
                </button>
              </div>
            </div>
          )}

          {!hasEditableFields && (
            <div className="panel">
              <h3 className="panel-title">Description</h3>
              <p className="ticket-description">{ticket.description}</p>
            </div>
          )}

          <div className="panel">
            <h3 className="panel-title">
              Conversation <span className="muted">({comments.length})</span>
            </h3>
            <CommentList comments={comments} currentUserId={user.id} />
            <form className="comment-form" onSubmit={addComment}>
              <textarea
                rows={3}
                value={commentText}
                onChange={(e) => setCommentText(e.target.value)}
                placeholder="Write a reply…"
                maxLength={5000}
              />
              <div className="form-actions">
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={busy || !commentText.trim()}
                >
                  Add comment
                </button>
              </div>
            </form>
          </div>
        </div>

        <aside className="detail-side">
          <div className="panel">
            <h3 className="panel-title">Workflow</h3>
            {canChangeStatus ? (
              <div className="status-actions">
                {nextStatuses(role, ticket.status).map((status) => (
                  <button
                    key={status}
                    type="button"
                    className="btn btn-outline"
                    disabled={busy}
                    onClick={() => changeStatus(status)}
                  >
                    → {label(status)}
                  </button>
                ))}
              </div>
            ) : (
              <p className="muted">No status actions available to you.</p>
            )}
          </div>

          {canAssign && (
            <div className="panel">
              <h3 className="panel-title">Assignment</h3>
              <Field label="Assigned agent">
                <select
                  value={ticket.assigned_agent_id ?? ""}
                  disabled={busy}
                  onChange={(e) => assignTo(e.target.value)}
                >
                  <option value="">Unassigned</option>
                  {agents.map((agent) => (
                    <option key={agent.id} value={agent.id}>
                      {agent.full_name}
                    </option>
                  ))}
                </select>
              </Field>
            </div>
          )}

          <div className="panel">
            <h3 className="panel-title">Information</h3>
            <dl className="meta-list">
              <div>
                <dt>Customer</dt>
                <dd>
                  {ticket.customer.full_name}
                  <br />
                  <span className="muted">{ticket.customer.email}</span>
                </dd>
              </div>
              <div>
                <dt>Assignee</dt>
                <dd>{ticket.assignee ? ticket.assignee.full_name : "Unassigned"}</dd>
              </div>
              <div>
                <dt>Created</dt>
                <dd>{formatDate(ticket.created_at)}</dd>
              </div>
              <div>
                <dt>Updated</dt>
                <dd>{formatDate(ticket.updated_at)}</dd>
              </div>
              <div>
                <dt>Resolved</dt>
                <dd>{ticket.resolved_at ? formatDate(ticket.resolved_at) : "—"}</dd>
              </div>
            </dl>
          </div>
        </aside>
      </div>
    </div>
  );
}
