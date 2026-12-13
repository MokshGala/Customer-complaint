import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { CoverageBadge } from "../components/Badges";
import { ErrorBox } from "../components/Notice";
import useFetch from "../components/useFetch";

export default function Clients() {
  const { data, error, loading } = useFetch("/clients/");
  const [search, setSearch] = useState("");
  const [onlyPaid, setOnlyPaid] = useState(false);

  const all = data || [];
  const needCover = all.filter((c) => c.coverage_today === "Paid").length;
  const shown = useMemo(() => {
    const q = search.trim().toLowerCase();
    return all.filter((c) =>
      (!onlyPaid || c.coverage_today === "Paid") &&
      (!q || [c.name, c.email, c.phone].some((v) => (v || "").toLowerCase().includes(q))));
  }, [all, search, onlyPaid]);

  return (
    <>
      <div className="page-head"><h1>Clients</h1></div>
      <ErrorBox>{error}</ErrorBox>
      {needCover > 0 && (
        <div className="notice notice-warn">
          {needCover} client{needCover === 1 ? " has" : "s have"} no active Warranty or AMC, so new complaints are Paid.
          Check whether their warranty or AMC is missing.{" "}
          {!onlyPaid && <button className="btn-link inline" onClick={() => setOnlyPaid(true)}>Show them</button>}
        </div>
      )}
      <div className="filters">
        <input type="search" placeholder="Search name, email or phone" value={search} onChange={(e) => setSearch(e.target.value)} />
        <label className="check"><input type="checkbox" checked={onlyPaid} onChange={(e) => setOnlyPaid(e.target.checked)} /> No active cover only</label>
      </div>
      {loading && !data ? <p className="muted">Loading…</p> : shown.length === 0 ? (
        <div className="card empty">No clients match.</div>
      ) : (
        <div className="table-wrap">
          <table className="tickets">
            <thead><tr><th>Client</th><th>Contact</th><th>Systems</th><th>Coverage today</th><th>Open tickets</th></tr></thead>
            <tbody>
              {shown.map((c) => (
                <tr key={c.id}>
                  <td data-label="Client"><div><Link className="ticket-no" to={`/coordinator/clients/${c.id}`}>{c.name}</Link></div></td>
                  <td data-label="Contact"><div>{c.phone}<div className="muted small">{c.email}</div></div></td>
                  <td data-label="Systems"><div>{c.systems.length ? c.systems.map((s) => s.type_label).join(", ") : <span className="muted">None yet</span>}</div></td>
                  <td data-label="Coverage"><div><CoverageBadge coverage={c.coverage_today} /></div></td>
                  <td data-label="Open"><div>{c.open_tickets}</div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
