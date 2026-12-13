import TicketList from "../components/TicketList";
import { ErrorBox } from "../components/Notice";
import useFetch from "../components/useFetch";

const ORDER = ["New", "Assigned", "In Progress", "Fixed", "On Hold", "Reopened", "Closed", "Cancelled"];

export default function Dashboard() {
  const { data: d, error, loading } = useFetch("/dashboard/");
  if (error) return <ErrorBox>{error}</ErrorBox>;
  if (loading && !d) return <p className="muted">Loading…</p>;
  const max = Math.max(1, ...ORDER.map((s) => d.by_status[s] || 0));

  return (
    <>
      <div className="page-head"><h1>Dashboard</h1><span className="muted">Read-only overview</span></div>

      <div className="stat-row">
        <div className="stat"><b>{d.open}</b><span>Open tickets</span></div>
        <div className={`stat ${d.overdue.length ? "stat-alert" : ""}`}><b>{d.overdue.length}</b><span>Overdue</span></div>
        <div className="stat"><b>{d.repeat.length}</b><span>Repeat</span></div>
        <div className="stat"><b>{d.total}</b><span>All time</span></div>
      </div>

      <div className="grid-2">
        <section className="card">
          <h2>Tickets by status</h2>
          <div className="bars">
            {ORDER.map((s) => (
              <div className="bar-row" key={s}>
                <span className="bar-label">{s}</span>
                <span className="bar-track"><span className="bar-fill" style={{ width: `${((d.by_status[s] || 0) / max) * 100}%` }} /></span>
                <span className="bar-val">{d.by_status[s] || 0}</span>
              </div>
            ))}
          </div>
          <p className="muted small">Coverage: {["Warranty", "AMC", "Paid"].map((c) => `${c} ${d.by_coverage[c] || 0}`).join(" · ")}</p>
        </section>

        <section className="card">
          <h2>Tickets per technician</h2>
          <table className="simple">
            <thead><tr><th>Technician</th><th>Open</th><th>Overdue</th><th>Fixed / closed</th></tr></thead>
            <tbody>
              {d.per_technician.map((t) => (
                <tr key={t.id}>
                  <td>{t.name}</td><td>{t.open}</td>
                  <td>{t.overdue ? <span className="badge overdue">{t.overdue}</span> : 0}</td>
                  <td>{t.fixed}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>

      <h2>Overdue</h2>
      <TicketList tickets={d.overdue} empty="Nothing is overdue." />
      <h2>Repeat problems</h2>
      <TicketList tickets={d.repeat} empty="No repeat tickets." />
    </>
  );
}
