import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, post } from "../api";
import AddSystemForm from "../components/AddSystemForm";
import { CoverageBadge, formatDate } from "../components/Badges";
import { ErrorBox, OkBox } from "../components/Notice";
import TicketList from "../components/TicketList";
import useFetch from "../components/useFetch";
import { todayISO } from "../dates";


// Warranty and AMC run 12 months: start + 1 year - 1 day (same rule as the server).
function plusOneYear(iso) {
  if (!iso) return "";
  const [y, m, d] = iso.split("-").map(Number);
  const end = new Date(Date.UTC(y + 1, m - 1, d === 29 && m === 2 ? 28 : d));
  end.setUTCDate(end.getUTCDate() - 1);
  return end.toISOString().slice(0, 10);
}

function contractState(c, today) {
  if (c.end_date < today) return ["Expired", "muted"];
  if (c.start_date > today) return ["Starts later", "upcoming"];
  return ["Active", "active"];
}

function AddContractForm({ client, onSaved }) {
  const firstInstall = client.systems.map((s) => s.installed_date).sort()[0];
  const hasWarranty = client.contracts.some((c) => c.type === "Warranty");
  const [type, setType] = useState(hasWarranty ? "AMC" : "Warranty");
  const [start, setStart] = useState(!hasWarranty && firstInstall ? firstInstall : todayISO());
  const [end, setEnd] = useState(plusOneYear(!hasWarranty && firstInstall ? firstInstall : todayISO()));
  const [endEdited, setEndEdited] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const errors = {
    start: !start ? "Enter the start date." : "",
    end: !end ? "Enter the end date." : end < start ? "The end date must be after the start date." : "",
  };

  function changeStart(v) {
    setStart(v);
    if (!endEdited) setEnd(plusOneYear(v));
  }

  async function save() {
    if (errors.start || errors.end) return;
    setBusy(true); setError("");
    try {
      onSaved(await post(`/clients/${client.id}/contracts/`, { type, start_date: start, end_date: end }), `${type} saved.`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="reason-box">
      <strong>Add Warranty or AMC</strong>
      <ErrorBox>{error}</ErrorBox>
      <div className="seg">
        {["Warranty", "AMC"].map((t) => (
          <label key={t} className={type === t ? "selected" : ""}>
            <input type="radio" name="ctype" checked={type === t} onChange={() => setType(t)} /> {t}
          </label>
        ))}
      </div>
      <div className="date-pair">
        <label className="field"><span>Start</span>
          <input type="date" value={start} onChange={(e) => changeStart(e.target.value)} />
          {errors.start && <small className="field-error">{errors.start}</small>}
        </label>
        <label className="field"><span>End</span>
          <input type="date" value={end} min={start} onChange={(e) => { setEnd(e.target.value); setEndEdited(true); }} />
          {errors.end && <small className="field-error">{errors.end}</small>}
        </label>
      </div>
      <small className="muted">
        {type === "Warranty" ? "Warranty usually starts on the handover date." : "AMC usually starts the day after the warranty or last AMC ends."}{" "}
        End is set to 12 months automatically. Tickets already reported keep their coverage.
      </small>
      <div className="actions">
        <button type="button" className="btn btn-primary" disabled={busy || !!errors.start || !!errors.end} onClick={save}>
          {busy ? "Saving…" : `Save ${type}`}
        </button>
      </div>
    </div>
  );
}

export default function ClientDetail() {
  const { id } = useParams();
  const { data: c, setData, error, loading } = useFetch(`/clients/${id}/`);
  const [ok, setOk] = useState("");
  const [actionError, setActionError] = useState("");
  const [addingSystem, setAddingSystem] = useState(false);
  const [addingContract, setAddingContract] = useState(false);
  const [confirmRemove, setConfirmRemove] = useState(null);

  if (error) return <ErrorBox>{error}</ErrorBox>;
  if (loading && !c) return <p className="muted">Loading…</p>;
  if (!c) return null;
  const today = todayISO();

  function saved(updated, message) {
    setData(updated); setOk(message); setActionError("");
    setAddingContract(false); setAddingSystem(false); setConfirmRemove(null);
  }

  async function remove(contract) {
    try {
      saved(await api(`/contracts/${contract.id}/`, { method: "DELETE" }), `${contract.type} removed.`);
    } catch (e) {
      setActionError(e.message);
    }
  }

  return (
    <div className="detail">
      <Link to="/coordinator/clients" className="back">← Clients</Link>
      <div className="page-head">
        <h1>{c.name}</h1>
        <div className="badges">
          <span className="muted">Coverage today</span> <CoverageBadge coverage={c.coverage_today} />
          <Link className="btn btn-primary" to={`/coordinator/new?client=${c.id}`}>+ New ticket</Link>
        </div>
      </div>
      <OkBox>{ok}</OkBox>
      <ErrorBox>{actionError}</ErrorBox>

      <div className="grid-2">
        <section className="card">
          <h2>Warranty &amp; AMC</h2>
          {c.coverage_today === "Paid" && (
            <p className="notice notice-warn">
              {c.contracts.length === 0 ? "No warranty or AMC recorded." : "No active warranty or AMC today."} New complaints from this client are Paid.
            </p>
          )}
          {c.contracts.length > 0 && (
            <ul className="contracts">
              {c.contracts.map((k) => {
                const [label, cls] = contractState(k, today);
                return (
                  <li key={k.id}>
                    <div>
                      <strong>{k.type}</strong> <span className={`state state-${cls}`}>{label}</span>
                      <div className="muted small">{formatDate(k.start_date)} → {formatDate(k.end_date)}</div>
                    </div>
                    {confirmRemove === k.id ? (
                      <span className="actions tight">
                        <button className="btn btn-secondary btn-sm" onClick={() => remove(k)}>Remove</button>
                        <button className="btn-link" onClick={() => setConfirmRemove(null)}>Keep</button>
                      </span>
                    ) : (
                      <button className="btn-link" onClick={() => setConfirmRemove(k.id)}>Remove…</button>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
          {addingContract ? <AddContractForm client={c} onSaved={saved} /> : (
            <button className="btn btn-secondary" onClick={() => setAddingContract(true)}>+ Add Warranty or AMC</button>
          )}
        </section>

        <section className="card">
          <h2>Details &amp; systems</h2>
          <dl className="facts">
            <dt>Phone</dt><dd><a href={`tel:${c.phone}`}>{c.phone || "—"}</a></dd>
            <dt>Email</dt><dd>{c.email}</dd>
            <dt>Address</dt><dd>{c.address || "—"}</dd>
            <dt>Login</dt><dd>{c.has_login ? "Has an account" : "No account yet"}</dd>
          </dl>
          <ul className="contracts">
            {c.systems.map((s) => (
              <li key={s.id}><div><strong>{s.type_label}</strong> <span className="muted">{s.brand}</span>
                <div className="muted small">Installed {formatDate(s.installed_date)}</div></div></li>
            ))}
            {c.systems.length === 0 && <li className="muted">No systems yet.</li>}
          </ul>
          {addingSystem ? (
            <AddSystemForm path={`/clients/${c.id}/systems/`} note="Add the warranty for it on the left if it is new."
              onAdded={(updated) => saved(updated, "System added.")} onCancel={() => setAddingSystem(false)} />
          ) : (
            <button className="btn btn-secondary" onClick={() => setAddingSystem(true)}>+ Add system</button>
          )}
        </section>
      </div>

      <h2>Recent tickets</h2>
      <TicketList tickets={c.tickets} showClient={false} empty="No tickets yet." />
    </div>
  );
}
