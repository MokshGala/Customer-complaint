import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { post } from "../api";
import { CoverageBadge, Flags, PriorityBadge, StatusBadge } from "../components/Badges";
import { ErrorBox } from "../components/Notice";
import useFetch from "../components/useFetch";
import { todayISO } from "../dates";


export default function Assign() {
  const { id } = useParams();
  const navigate = useNavigate();
  const ticket = useFetch(`/tickets/${id}/`);
  const techs = useFetch("/technicians/");
  const [tech, setTech] = useState("");
  const [visitDate, setVisitDate] = useState(todayISO());
  const [priority, setPriority] = useState("");
  const [paidTold, setPaidTold] = useState(false);
  const [touched, setTouched] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const t = ticket.data;
  useEffect(() => {
    if (!t) return;
    setPriority(t.priority);
    if (t.assigned_to) setTech(String(t.assigned_to));
    if (t.visit_date && t.visit_date >= todayISO()) setVisitDate(t.visit_date);
  }, [t]);

  const errors = {
    tech: !tech ? "Pick a technician." : "",
    date: !visitDate ? "Pick a visit date." : visitDate < todayISO() ? "The visit date cannot be in the past." : "",
    paid: t?.coverage === "Paid" && !paidTold ? "Tell the client the charge first, then tick this." : "",
  };
  const invalid = Object.values(errors).some(Boolean);

  async function submit(e) {
    e.preventDefault();
    setTouched(true);
    if (invalid) return;
    setBusy(true); setError("");
    try {
      await post(`/tickets/${id}/assign/`, { technician: Number(tech), visit_date: visitDate, priority });
      navigate(`/tickets/${id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (ticket.error) return <ErrorBox>{ticket.error}</ErrorBox>;
  if (!t) return <p className="muted">Loading…</p>;

  return (
    <div className="narrow">
      <Link to={`/tickets/${id}`} className="back">← {t.ticket_no}</Link>
      <div className="page-head"><h1>Assign {t.ticket_no}</h1></div>
      <div className="card">
        <div className="badges"><StatusBadge status={t.status} /> <CoverageBadge coverage={t.coverage} /> <PriorityBadge priority={t.priority} /> <Flags ticket={t} /></div>
        <p><strong>{t.client_name}</strong> · {t.system_label}</p>
        <p className="problem">{t.problem}</p>
      </div>

      <form className="card form" onSubmit={submit} noValidate>
        <ErrorBox>{error || techs.error}</ErrorBox>

        <fieldset className="field">
          <legend>Confirm urgency</legend>
          <div className="seg">
            {["Urgent", "Normal", "Low"].map((p) => (
              <label key={p} className={priority === p ? "selected" : ""}>
                <input type="radio" name="priority" checked={priority === p} onChange={() => setPriority(p)} /> {p}
              </label>
            ))}
          </div>
          {priority !== t.priority && <small className="muted">The due date will move to match the new priority.</small>}
        </fieldset>

        <fieldset className="field">
          <legend>Technician</legend>
          <div className="choice-grid">
            {(techs.data || []).map((tc) => (
              <label key={tc.id} className={`choice ${String(tc.id) === tech ? "selected" : ""}`}>
                <input type="radio" name="tech" value={tc.id} checked={String(tc.id) === tech} onChange={(e) => setTech(e.target.value)} />
                <strong>{tc.name}</strong>
                <span className="muted">{tc.open_count} open job{tc.open_count === 1 ? "" : "s"}</span>
              </label>
            ))}
          </div>
          {touched && errors.tech && <small className="field-error">{errors.tech}</small>}
        </fieldset>

        <label className="field">
          <span>Visit date</span>
          <input type="date" value={visitDate} min={todayISO()} onChange={(e) => setVisitDate(e.target.value)} />
          {(touched || visitDate) && errors.date && <small className="field-error">{errors.date}</small>}
        </label>

        {t.coverage === "Paid" && (
          <label className="check paid-check">
            <input type="checkbox" checked={paidTold} onChange={(e) => setPaidTold(e.target.checked)} />
            This is a <b>Paid</b> visit. I have told the client the charge and they agreed.
          </label>
        )}
        {touched && errors.paid && <small className="field-error">{errors.paid}</small>}

        <button className="btn btn-primary btn-block" disabled={busy}>{busy ? "Saving…" : t.assigned_to ? "Save assignment" : "Assign"}</button>
      </form>
    </div>
  );
}
