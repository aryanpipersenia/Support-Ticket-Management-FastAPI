import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { ticketsApi, usersApi } from "../api/endpoints";
import { extractError } from "../api/client";
import { Badge, EmptyState, ErrorAlert, Pagination, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { CATEGORIES, PRIORITIES, STATUSES, label } from "../constants";
import { formatDate } from "../utils/format";

const PAGE_SIZE = 10;

const SORT_FIELDS = [
  { value: "created_at", label: "Created" },
  { value: "updated_at", label: "Updated" },
  { value: "priority", label: "Priority" },
  { value: "status", label: "Status" },
  { value: "id", label: "ID" },
];

const EMPTY_FILTERS = {
  status: "",
  priority: "",
  category: "",
  assigned_agent_id: "",
  search: "",
};

export default function TicketsPage() {
  const { role } = useAuth();
  const navigate = useNavigate();
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [searchInput, setSearchInput] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortDir, setSortDir] = useState("desc");
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ items: [], total: 0, pages: 0 });
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Debounce the free-text search so we do not hit the API on every keystroke.
  useEffect(() => {
    const handle = setTimeout(() => {
      setFilters((prev) => ({ ...prev, search: searchInput.trim() }));
      setPage(1);
    }, 350);
    return () => clearTimeout(handle);
  }, [searchInput]);

  // Admins can filter by assignee.
  useEffect(() => {
    if (role !== "ADMIN") return;
    usersApi.agents(true).then(setAgents).catch(() => setAgents([]));
  }, [role]);

  const params = useMemo(() => {
    const query = { page, size: PAGE_SIZE, sort_by: sortBy, sort_dir: sortDir };
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== "" && value != null) query[key] = value;
    });
    return query;
  }, [filters, page, sortBy, sortDir]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    ticketsApi
      .list(params)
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
  }, [params]);

  const updateFilter = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const resetFilters = () => {
    setFilters(EMPTY_FILTERS);
    setSearchInput("");
    setPage(1);
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Tickets</h1>
          <p className="muted">
            {role === "CUSTOMER"
              ? "Tickets you have created."
              : role === "AGENT"
                ? "Tickets assigned to you."
                : "All tickets across the system."}
          </p>
        </div>
        {role === "CUSTOMER" && (
          <Link to="/tickets/new" className="btn btn-primary">
            + New ticket
          </Link>
        )}
      </header>

      <div className="filter-bar">
        <input
          type="search"
          className="filter-search"
          placeholder="Search title or description…"
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
        />
        <select value={filters.status} onChange={(e) => updateFilter("status", e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {label(s)}
            </option>
          ))}
        </select>
        <select value={filters.priority} onChange={(e) => updateFilter("priority", e.target.value)}>
          <option value="">All priorities</option>
          {PRIORITIES.map((p) => (
            <option key={p} value={p}>
              {label(p)}
            </option>
          ))}
        </select>
        <select value={filters.category} onChange={(e) => updateFilter("category", e.target.value)}>
          <option value="">All categories</option>
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {label(c)}
            </option>
          ))}
        </select>
        {role === "ADMIN" && (
          <select
            value={filters.assigned_agent_id}
            onChange={(e) => updateFilter("assigned_agent_id", e.target.value)}
          >
            <option value="">All assignees</option>
            {agents.map((agent) => (
              <option key={agent.id} value={agent.id}>
                {agent.full_name}
              </option>
            ))}
          </select>
        )}
        <select
          value={`${sortBy}:${sortDir}`}
          onChange={(e) => {
            const [field, dir] = e.target.value.split(":");
            setSortBy(field);
            setSortDir(dir);
            setPage(1);
          }}
        >
          {SORT_FIELDS.flatMap((field) => [
            <option key={`${field.value}:desc`} value={`${field.value}:desc`}>
              {field.label} ↓
            </option>,
            <option key={`${field.value}:asc`} value={`${field.value}:asc`}>
              {field.label} ↑
            </option>,
          ])}
        </select>
        <button type="button" className="btn btn-ghost" onClick={resetFilters}>
          Reset
        </button>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      {loading ? (
        <Spinner />
      ) : data.items.length === 0 ? (
        <EmptyState
          title="No tickets found"
          hint="Try clearing the filters or changing your search term."
        />
      ) : (
        <>
          <div className="panel panel-flush">
            <table className="table table-hover">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Updated</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((ticket) => (
                  <tr
                    key={ticket.id}
                    className="row-clickable"
                    onClick={() => navigate(`/tickets/${ticket.id}`)}
                  >
                    <td className="muted">#{ticket.id}</td>
                    <td className="cell-title">{ticket.title}</td>
                    <td>
                      <Badge value={ticket.category} kind="category" />
                    </td>
                    <td>
                      <Badge value={ticket.priority} kind="priority" />
                    </td>
                    <td>
                      <Badge value={ticket.status} kind="status" />
                    </td>
                    <td className="muted">{formatDate(ticket.updated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      )}
    </div>
  );
}
