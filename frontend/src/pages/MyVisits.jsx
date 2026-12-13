import { Link } from "react-router-dom";
import { CoverageBadge, Flags, PriorityBadge, StatusBadge, formatDate } from "../components/Badges";
import { ErrorBox } from "../components/Notice";
import useFetch from "../components/useFetch";

function VisitCard({ t }) {
  return (
    <Link to={`/tickets/${t.id}`} className={`card visit-card ${t.is_overdue ? "overdue-card" : ""}`}>
      <div className="visit-top">
        <span className="ticket-no">{t.ticket_no}</span>
        <span className="muted small">Visit {formatDate(t.visit_date)}</span>
      </div>
      <div><strong>{t.client_name}</strong> · {t.system_label}</div>
      <p className="muted clamp">{t.problem}</p>
      <div className="badges"><StatusBadge status={t.status} /> <PriorityBadge priority={t.priority} /> <CoverageBadge coverage={t.coverage} /> <Flags ticket={t} /></div>
    </Link>
  );
}

export default function MyVisits() {
  const { data, error, loading } = useFetch("/tickets/");
  const all = data || [];
  const todo = all.filter((t) => ["Assigned", "In Progress"].includes(t.status))
    .sort((a, b) => (a.visit_date || "").localeCompare(b.visit_date || ""));
  const done = all.filter((t) => !["Assigned", "In Progress"].includes(t.status));

  return (
    <>
      <div className="page-head"><h1>My visits</h1></div>
      <ErrorBox>{error}</ErrorBox>
      {loading && !data && <p className="muted">Loading…</p>}
      <h2>To do ({todo.length})</h2>
      {todo.length === 0 && data && <div className="card empty">No visits assigned to you right now.</div>}
      <div className="card-grid">{todo.map((t) => <VisitCard key={t.id} t={t} />)}</div>
      {done.length > 0 && (
        <>
          <h2>Earlier</h2>
          <div className="card-grid">{done.map((t) => <VisitCard key={t.id} t={t} />)}</div>
        </>
      )}
    </>
  );
}
