import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { dashboardApi } from "../api/endpoints";
import { extractError } from "../api/client";
import { ErrorAlert, Spinner, StatCard } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { label } from "../constants";
import { formatDate } from "../utils/format";

function StatusBadge({ value }) {
  const slug = String(value).toLowerCase().replace(/_/g, "-");
  return <span className={`badge badge-status-${slug}`}>{label(value)}</span>;
}

// Compact one-line bar showing how counts are distributed across a dimension.
function Distribution({ title, data }) {
  const entries = Object.entries(data ?? {});
  const max = Math.max(1, ...entries.map(([, count]) => count));
  return (
    <div className="panel">
      <h3 className="panel-title">{title}</h3>
      <div className="distribution">
        {entries.length === 0 && <p className="muted">No data yet.</p>}
        {entries.map(([key, count]) => (
          <div className="distribution-row" key={key}>
            <span className="distribution-label">{label(key)}</span>
            <div className="distribution-bar">
              <span style={{ width: `${(count / max) * 100}%` }} />
            </div>
            <span className="distribution-count">{count}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function RecentTickets({ title, tickets }) {
  return (
    <div className="panel">
      <h3 className="panel-title">{title}</h3>
      {(!tickets || tickets.length === 0) && <p className="muted">No tickets yet.</p>}
      {tickets?.length > 0 && (
        <table className="table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Status</th>
              <th>Updated</th>
            </tr>
          </thead>
          <tbody>
            {tickets.map((ticket) => (
              <tr key={ticket.id}>
                <td>
                  <Link to={`/tickets/${ticket.id}`} className="link">
                    #{ticket.id} · {ticket.title}
                  </Link>
                </td>
                <td>
                  <StatusBadge value={ticket.status} />
                </td>
                <td className="muted">{formatDate(ticket.updated_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    const fetcher =
      user.role === "ADMIN"
        ? dashboardApi.admin
        : user.role === "AGENT"
          ? dashboardApi.agent
          : dashboardApi.customer;

    fetcher()
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err) => {
        if (active) setError(extractError(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [user.role]);

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Dashboard</h1>
          <p className="muted">
            Welcome back, {user.full_name}. Here is your {label(user.role).toLowerCase()} overview.
          </p>
        </div>
      </header>

      <ErrorAlert message={error} />

      {loading && <Spinner />}

      {!loading && data && user.role === "ADMIN" && (
        <>
          <div className="stat-grid">
            <StatCard title="Total tickets" value={data.total_tickets} accent="primary" />
            <StatCard title="Open" value={data.open_tickets} accent="info" />
            <StatCard title="In progress" value={data.in_progress_tickets} accent="warn" />
            <StatCard title="Waiting" value={data.waiting_tickets} />
            <StatCard title="Resolved" value={data.resolved_tickets} accent="success" />
            <StatCard title="Closed" value={data.closed_tickets} />
            <StatCard title="Users" value={data.total_users} />
            <StatCard title="Agents" value={data.total_agents} />
          </div>

          <div className="panel-grid">
            <Distribution title="Tickets by status" data={data.tickets_by_status} />
            <Distribution title="Tickets by priority" data={data.tickets_by_priority} />
            <Distribution title="Tickets by category" data={data.tickets_by_category} />
          </div>

          <div className="panel">
            <h3 className="panel-title">Agent workload</h3>
            {data.agent_workload.length === 0 && <p className="muted">No agents yet.</p>}
            {data.agent_workload.length > 0 && (
              <table className="table">
                <thead>
                  <tr>
                    <th>Agent</th>
                    <th>Assigned</th>
                    <th>Open</th>
                    <th>In progress</th>
                    <th>Waiting</th>
                    <th>Resolved</th>
                  </tr>
                </thead>
                <tbody>
                  {data.agent_workload.map((agent) => (
                    <tr key={agent.agent_id}>
                      <td>
                        <strong>{agent.full_name}</strong>
                        <br />
                        <span className="muted">{agent.email}</span>
                      </td>
                      <td>{agent.assigned_total}</td>
                      <td>{agent.open}</td>
                      <td>{agent.in_progress}</td>
                      <td>{agent.waiting_for_customer}</td>
                      <td>{agent.resolved}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}

      {!loading && data && user.role === "AGENT" && (
        <>
          <div className="stat-grid">
            <StatCard title="Assigned to me" value={data.assigned_total} accent="primary" />
            <StatCard title="Open" value={data.open_tickets} accent="info" />
            <StatCard title="In progress" value={data.in_progress_tickets} accent="warn" />
            <StatCard title="Waiting" value={data.waiting_tickets} />
            <StatCard title="Resolved" value={data.resolved_tickets} accent="success" />
          </div>
          <div className="panel-grid">
            <Distribution title="My tickets by priority" data={data.tickets_by_priority} />
          </div>
          <RecentTickets title="Recently updated" tickets={data.recently_updated} />
        </>
      )}

      {!loading && data && user.role === "CUSTOMER" && (
        <>
          <div className="stat-grid">
            <StatCard title="My tickets" value={data.total_tickets} accent="primary" />
            <StatCard title="Open" value={data.open_tickets} accent="info" />
            <StatCard title="In progress" value={data.in_progress_tickets} accent="warn" />
            <StatCard title="Waiting" value={data.waiting_tickets} />
            <StatCard title="Resolved" value={data.resolved_tickets} accent="success" />
            <StatCard title="Closed" value={data.closed_tickets} />
          </div>
          <div className="panel-grid">
            <Distribution title="My tickets by status" data={data.tickets_by_status} />
          </div>
          <RecentTickets title="Recently created" tickets={data.recently_created} />
        </>
      )}
    </div>
  );
}
