import { useEffect, useMemo, useState } from "react";

import { usersApi } from "../api/endpoints";
import { extractError } from "../api/client";
import { Badge, EmptyState, ErrorAlert, Pagination, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { ROLES, label } from "../constants";
import { formatDate } from "../utils/format";

const PAGE_SIZE = 10;
const EMPTY_FILTERS = { role: "", is_active: "", search: "" };

export default function UsersPage() {
  const { user: currentUser } = useAuth();
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [searchInput, setSearchInput] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ items: [], total: 0, pages: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const handle = setTimeout(() => {
      setFilters((prev) => ({ ...prev, search: searchInput.trim() }));
      setPage(1);
    }, 350);
    return () => clearTimeout(handle);
  }, [searchInput]);

  const params = useMemo(() => {
    const query = { page, size: PAGE_SIZE };
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== "") query[key] = value;
    });
    return query;
  }, [filters, page]);

  const refresh = useMemo(
    () => () => {
      setLoading(true);
      setError("");
      return usersApi
        .list(params)
        .then(setData)
        .catch((err) => setError(extractError(err)))
        .finally(() => setLoading(false));
    },
    [params]
  );

  useEffect(() => {
    refresh();
  }, [refresh]);

  const updateFilter = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const run = async (action, message, after) => {
    setError("");
    setNotice("");
    try {
      await action();
      setNotice(message);
      if (after) await after();
    } catch (err) {
      setError(extractError(err));
    }
  };

  const changeRole = (user, role) =>
    run(
      () => usersApi.updateRole(user.id, role),
      `${user.full_name} is now a ${label(role)}.`,
      refresh
    );

  const toggleStatus = (user) =>
    run(
      () => usersApi.updateStatus(user.id, !user.is_active),
      `${user.full_name} was ${user.is_active ? "deactivated" : "activated"}.`,
      refresh
    );

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Users</h1>
          <p className="muted">Manage accounts, roles and access.</p>
        </div>
      </header>

      <div className="filter-bar">
        <input
          type="search"
          className="filter-search"
          placeholder="Search name or email…"
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
        />
        <select value={filters.role} onChange={(e) => updateFilter("role", e.target.value)}>
          <option value="">All roles</option>
          {ROLES.map((r) => (
            <option key={r} value={r}>
              {label(r)}
            </option>
          ))}
        </select>
        <select value={filters.is_active} onChange={(e) => updateFilter("is_active", e.target.value)}>
          <option value="">Any status</option>
          <option value="true">Active</option>
          <option value="false">Inactive</option>
        </select>
        <button
          type="button"
          className="btn btn-ghost"
          onClick={() => {
            setFilters(EMPTY_FILTERS);
            setSearchInput("");
            setPage(1);
          }}
        >
          Reset
        </button>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />
      {notice && (
        <div className="alert alert-success">
          <span>{notice}</span>
          <button type="button" className="alert-close" onClick={() => setNotice("")}>
            ×
          </button>
        </div>
      )}

      {loading ? (
        <Spinner />
      ) : data.items.length === 0 ? (
        <EmptyState title="No users found" hint="Adjust the filters to see more results." />
      ) : (
        <>
          <div className="panel panel-flush">
            <table className="table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Joined</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((user) => {
                  const isSelf = user.id === currentUser.id;
                  return (
                    <tr key={user.id}>
                      <td>
                        {user.full_name}
                        {isSelf && <span className="tag-you">you</span>}
                      </td>
                      <td className="muted">{user.email}</td>
                      <td>
                        <select
                          value={user.role}
                          disabled={isSelf}
                          title={isSelf ? "You cannot change your own role" : undefined}
                          onChange={(e) => changeRole(user, e.target.value)}
                        >
                          {ROLES.map((r) => (
                            <option key={r} value={r}>
                              {label(r)}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td>
                        <Badge
                          kind={user.is_active ? "tag" : "muted"}
                          value={user.is_active ? "ACTIVE" : "INACTIVE"}
                        />
                      </td>
                      <td className="muted">{formatDate(user.created_at)}</td>
                      <td>
                        <button
                          type="button"
                          className={`btn ${user.is_active ? "btn-ghost" : "btn-outline"}`}
                          disabled={isSelf}
                          title={isSelf ? "You cannot change your own status" : undefined}
                          onClick={() => toggleStatus(user)}
                        >
                          {user.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      )}
    </div>
  );
}
