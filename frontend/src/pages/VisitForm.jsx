import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { post } from "../api";
import { ErrorBox } from "../components/Notice";
import useFetch from "../components/useFetch";
import { todayISO } from "../dates";


export default function VisitForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: t, error: loadError } = useFetch(`/tickets/${id}/`);
  const [found, setFound] = useState("");
  const [done, setDone] = useState("");
  const [visitDate, setVisitDate] = useState(todayISO());
  const [touched, setTouched] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const errors = {
    found: found.trim().length < 5 ? "Say what was wrong (at least 5 characters)." : "",
    done: done.trim().length < 5 ? "Say what you did (at least 5 characters)." : "",
    date: !visitDate ? "Pick the visit date." : visitDate > todayISO() ? "The visit date cannot be in the future." : "",
  };
  const invalid = Object.values(errors).some(Boolean);

  async function submit(e) {
    e.preventDefault();
    setTouched({ found: true, done: true, date: true });
    if (invalid) return;
    setBusy(true); setError("");
    try {
      await post(`/tickets/${id}/visit/`, { problem_found: found.trim(), work_done: done.trim(), visit_date: visitDate });
      navigate(`/tickets/${id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (loadError) return <ErrorBox>{loadError}</ErrorBox>;
  if (!t) return <p className="muted">Loading…</p>;
  if (!["Assigned", "In Progress"].includes(t.status)) {
    return <div className="narrow"><ErrorBox>This ticket is {t.status}; there is no visit to record.</ErrorBox><Link to={`/tickets/${id}`}>Back to ticket</Link></div>;
  }

  return (
    <div className="narrow">
      <Link to={`/tickets/${id}`} className="back">← {t.ticket_no}</Link>
      <div className="page-head"><h1>Visit form · {t.ticket_no}</h1></div>
      <div className="card">
        <p><strong>{t.client_name}</strong> · {t.system_label}</p>
        <p className="problem">{t.problem}</p>
      </div>
      <form className="card form" onSubmit={submit} noValidate>
        <ErrorBox>{error}</ErrorBox>
        <label className="field">
          <span>What was wrong?</span>
          <textarea rows={3} value={found} onChange={(e) => setFound(e.target.value)} onBlur={() => setTouched((x) => ({ ...x, found: true }))}
            placeholder="e.g. Loose neutral on dimmer module 3" aria-invalid={touched.found && !!errors.found} />
          {touched.found && errors.found && <small className="field-error">{errors.found}</small>}
        </label>
        <label className="field">
          <span>What did you do?</span>
          <textarea rows={3} value={done} onChange={(e) => setDone(e.target.value)} onBlur={() => setTouched((x) => ({ ...x, done: true }))}
            placeholder="e.g. Re-terminated wire, tested all scenes" aria-invalid={touched.done && !!errors.done} />
          {touched.done && errors.done && <small className="field-error">{errors.done}</small>}
        </label>
        <label className="field">
          <span>Visit date</span>
          <input type="date" value={visitDate} max={todayISO()} onChange={(e) => setVisitDate(e.target.value)} />
          {touched.date && errors.date && <small className="field-error">{errors.date}</small>}
        </label>
        <p className="muted small">Submitting marks the ticket <b>Fixed</b>. It closes only after the client confirms it works.</p>
        <button className="btn btn-primary btn-block btn-lg" disabled={busy}>{busy ? "Saving…" : "Mark as fixed"}</button>
      </form>
    </div>
  );
}
