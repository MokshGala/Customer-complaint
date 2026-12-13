import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { post } from "../api";
import { CoverageBadge } from "../components/Badges";
import { ErrorBox, OkBox, WarnBox } from "../components/Notice";
import useFetch from "../components/useFetch";
import AddSystemForm from "../components/AddSystemForm";

const PRIORITIES = [
  ["Urgent", "Safety risk or the whole system is down", "Same day"],
  ["Normal", "Something stopped working", "Within 2 days"],
  ["Low", "Small issue", "Within a week"],
];

export default function NewComplaint({ onBehalf = false }) {
  const [params] = useSearchParams();
  const welcome = params.get("welcome") === "1";
  const [adding, setAdding] = useState(false);
  // Coordinators pick a client first; clients only see their own systems.
  const clients = useFetch(onBehalf ? "/clients/" : null);
  const ownSystems = useFetch(onBehalf ? null : "/systems/");

  const [clientId, setClientId] = useState(onBehalf ? params.get("client") || "" : "");
  const [systemId, setSystemId] = useState("");
  const [problem, setProblem] = useState("");
  const [priority, setPriority] = useState("Normal");
  const [touched, setTouched] = useState({});
  const [check, setCheck] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState(null);

  const systems = useMemo(() => {
    if (!onBehalf) return ownSystems.data || [];
    const c = (clients.data || []).find((c) => String(c.id) === String(clientId));
    return c ? c.systems : [];
  }, [onBehalf, ownSystems.data, clients.data, clientId]);

  useEffect(() => { if (systems.length === 1) setSystemId(String(systems[0].id)); }, [systems]);

  // Step 2 "Check": show coverage and duplicate/repeat warnings as soon as a system is picked.
  useEffect(() => {
    setCheck(null);
    if (!systemId) return;
    let live = true;
    post("/tickets/check/", { system: Number(systemId) }).then((d) => live && setCheck(d)).catch(() => {});
    return () => { live = false; };
  }, [systemId]);

  const errors = {
    client: onBehalf && !clientId ? "Pick the client." : "",
    system: !systemId ? "Pick the system with the problem." : "",
    problem: problem.trim().length < 10 ? "Describe the problem in a few words (at least 10 characters)."
      : problem.trim().length > 2000 ? "Please keep it under 2000 characters." : "",
  };
  const invalid = Object.values(errors).some(Boolean);

  async function submit(e) {
    e.preventDefault();
    setTouched({ client: true, system: true, problem: true });
    if (invalid) return;
    setBusy(true);
    setError("");
    try {
      const res = await post("/tickets/", { system: Number(systemId), problem: problem.trim(), priority });
      setCreated(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setCreated(null); setProblem(""); setPriority("Normal"); setTouched({}); setCheck(null);
    if (onBehalf) { setClientId(""); setSystemId(""); }
  }

  if (created) {
    const t = created.ticket;
    return (
      <div className="narrow">
        <div className="card success-card">
          <h1>Ticket {t.ticket_no} created</h1>
          <p>Coverage: <CoverageBadge coverage={t.coverage} /> · Due by {t.due_date}</p>
          <WarnBox items={created.warnings} />
          <p className="muted">
            {onBehalf ? "Tell the client their ticket number." : "A coordinator will assign a technician and confirm the visit date."}
          </p>
          <div className="actions">
            <Link className="btn btn-primary" to={`/tickets/${t.id}`}>View ticket</Link>
            <button className="btn btn-secondary" onClick={reset}>Report another</button>
          </div>
        </div>
      </div>
    );
  }

  const coverageWarnings = check ? [
    ...(check.duplicates.length ? [`This system already has an open ticket: ${check.duplicates.map((d) => `${d.ticket_no} (${d.status})`).join(", ")}.`] : []),
    ...(check.is_repeat ? ["This system had a ticket closed in the last 30 days. It will be marked Repeat."] : []),
  ] : [];

  return (
    <div className="narrow">
      <div className="page-head"><h1>{onBehalf ? "New ticket for a client" : "Report a problem"}</h1></div>
      {onBehalf && <p className="muted">For a client who called or sent a WhatsApp message. It becomes a normal ticket.</p>}
      {welcome && <OkBox>Welcome! Your account is ready. Add the system that needs attention, then describe the problem.</OkBox>}
      <form className="card form" onSubmit={submit} noValidate>
        <ErrorBox>{error || clients.error || ownSystems.error}</ErrorBox>

        {onBehalf && (
          <label className="field">
            <span>Client</span>
            <select value={clientId} onChange={(e) => { setClientId(e.target.value); setSystemId(""); }}
              onBlur={() => setTouched((t) => ({ ...t, client: true }))}>
              <option value="">Choose a client…</option>
              {(clients.data || []).map((c) => <option key={c.id} value={c.id}>{c.name} · {c.phone}</option>)}
            </select>
            {touched.client && errors.client && <small className="field-error">{errors.client}</small>}
          </label>
        )}

        <fieldset className="field">
          <legend>Which system?</legend>
          {onBehalf && systems.length === 0 && <p className="muted">{!clientId ? "Choose a client first." : "This client has no systems yet. Add them on the Clients page."}</p>}
          <div className="choice-grid">
            {systems.map((s) => (
              <label key={s.id} className={`choice ${String(s.id) === systemId ? "selected" : ""}`}>
                <input type="radio" name="system" value={s.id} checked={String(s.id) === systemId}
                  onChange={(e) => { setSystemId(e.target.value); setTouched((t) => ({ ...t, system: true })); }} />
                <strong>{s.type_label}</strong>
                <span className="muted">{s.brand} · installed {s.installed_date}</span>
              </label>
            ))}
          </div>
          {!onBehalf && ownSystems.data && (adding || systems.length === 0) && (
            <AddSystemForm
              onAdded={(sys) => { ownSystems.setData((list) => [...(list || []), sys]); setSystemId(String(sys.id)); setAdding(false); }}
              onCancel={systems.length ? () => setAdding(false) : null}
            />
          )}
          {!onBehalf && !adding && systems.length > 0 && (
            <button type="button" className="btn btn-link add-link" onClick={() => setAdding(true)}>+ My system is not listed</button>
          )}
          {touched.system && errors.system && <small className="field-error">{errors.system}</small>}
        </fieldset>

        {check && (
          <div className="check-row">
            <span>Coverage today:</span> <CoverageBadge coverage={check.coverage} />
            {check.coverage === "Paid" && <span className="muted"> · No active Warranty or AMC. We will tell you the charge before the visit.</span>}
          </div>
        )}
        <WarnBox items={coverageWarnings} />

        <label className="field">
          <span>What is wrong?</span>
          <textarea rows={4} maxLength={2000} value={problem} placeholder="e.g. Living room lights do not respond to the keypad"
            onChange={(e) => setProblem(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, problem: true }))}
            aria-invalid={touched.problem && !!errors.problem} />
          {touched.problem && errors.problem && <small className="field-error">{errors.problem}</small>}
        </label>

        <fieldset className="field">
          <legend>How urgent is it?</legend>
          <div className="choice-grid three">
            {PRIORITIES.map(([value, desc, when]) => (
              <label key={value} className={`choice prio-choice-${value.toLowerCase()} ${priority === value ? "selected" : ""}`}>
                <input type="radio" name="priority" value={value} checked={priority === value} onChange={() => setPriority(value)} />
                <strong>{value}</strong>
                <span className="muted">{desc}</span>
                <span className="small">{when}</span>
              </label>
            ))}
          </div>
          {!onBehalf && <small className="muted">The coordinator confirms the urgency.</small>}
        </fieldset>

        <button className="btn btn-primary btn-block" disabled={busy}>{busy ? "Sending…" : "Submit complaint"}</button>
      </form>
    </div>
  );
}
