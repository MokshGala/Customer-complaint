import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, qs } from "../api";
import TicketList from "../components/TicketList";
import { ErrorBox } from "../components/Notice";

const STATUS_TABS = [
  ["Needs action", "New,Reopened"],
  ["Open", "open"],
  ["Assigned", "Assigned,In Progress"],
  ["Fixed (awaiting client)", "Fixed"],
  ["On Hold", "On Hold"],
  ["Closed", "Closed,Cancelled"],
  ["All", ""],
];

export default function Inbox() {
  const [tab, setTab] = useState("New,Reopened");
  const [coverage, setCoverage] = useState("");
  const [overdue, setOverdue] = useState(false);
  const [search, setSearch] = useState("");
  const [tickets, setTickets] = useState([]);
  const [counts, setCounts] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  // Refetch whenever a filter changes, without reloading the page.
  useEffect(() => {
    let live = true;
    const t = setTimeout(() => {
      setLoading(true);
      const params = {
        status: tab === "open" ? "" : tab,
        open: tab === "open" ? "true" : "",
        coverage, overdue: overdue ? "true" : "", q: search.trim(),
      };
      api(`/tickets/${qs(params)}`)
        .then((d) => { if (live) { setTickets(d); setError(""); } })
        .catch((e) => live && setError(e.message))
        .finally(() => live && setLoading(false));
    }, search ? 250 : 0);
    return () => { live = false; clearTimeout(t); };
  }, [tab, coverage, overdue, search]);

  useEffect(() => { api("/dashboard/").then(setCounts).catch(() => {}); }, []);

  return (
    <>
      <div className="page-head">
        <h1>Inbox</h1>
        <Link to="/coordinator/new" className="btn btn-primary">+ New ticket for a client</Link>
      </div>
      {counts && (
        <div className="stat-row">
          <button className="stat" onClick={() => { setTab("New,Reopened"); setOverdue(false); }}>
            <b>{counts.by_status.New + counts.by_status.Reopened}</b><span>Need assigning</span>
          </button>
          <button className={`stat ${counts.overdue.length ? "stat-alert" : ""}`} onClick={() => { setTab("open"); setOverdue(true); }}>
            <b>{counts.overdue.length}</b><span>Overdue</span>
          </button>
          <button className="stat" onClick={() => { setTab("Fixed"); setOverdue(false); }}>
            <b>{counts.by_status.Fixed}</b><span>Awaiting client</span>
          </button>
          <button className="stat" onClick={() => { setTab("On Hold"); setOverdue(false); }}>
            <b>{counts.by_status["On Hold"]}</b><span>On hold</span>
          </button>
        </div>
      )}

      <div className="tabs" role="tablist">
        {STATUS_TABS.map(([label, value]) => (
          <button key={label} role="tab" aria-selected={tab === value} className={tab === value ? "tab active" : "tab"} onClick={() => setTab(value)}>
            {label}
          </button>
        ))}
      </div>

      <div className="filters">
        <input type="search" placeholder="Search ticket no, client or problem" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select value={coverage} onChange={(e) => setCoverage(e.target.value)} aria-label="Coverage">
          <option value="">All coverage</option><option>Warranty</option><option>AMC</option><option>Paid</option>
        </select>
        <label className="check"><input type="checkbox" checked={overdue} onChange={(e) => setOverdue(e.target.checked)} /> Overdue only</label>
        {loading && <span className="muted small">Updating…</span>}
      </div>

      <ErrorBox>{error}</ErrorBox>
      <TicketList tickets={tickets} empty="Nothing matches these filters." />
    </>
  );
}
