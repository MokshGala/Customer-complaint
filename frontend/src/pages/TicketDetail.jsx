import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { post } from "../api";
import { useAuth } from "../auth";
import { CoverageBadge, Flags, PriorityBadge, StatusBadge, formatDate, formatDateTime } from "../components/Badges";
import { ErrorBox, OkBox, WarnBox } from "../components/Notice";
import useFetch from "../components/useFetch";

// A button that opens a small inline reason box before doing the action.
function ReasonAction({ label, placeholder, onConfirm, variant = "secondary", presets = [] }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  if (!open) return <button className={`btn btn-${variant}`} onClick={() => setOpen(true)}>{label}</button>;
  return (
    <div className="reason-box">
      <div className="presets">
        {presets.map((p) => <button key={p} type="button" className="chip" onClick={() => setReason(p)}>{p}</button>)}
      </div>
      <input value={reason} placeholder={placeholder} autoFocus onChange={(e) => setReason(e.target.value)} />
      {!reason.trim() && <small className="field-error">A reason is needed.</small>}
      <div className="actions">
        <button className={`btn btn-${variant}`} disabled={!reason.trim()} onClick={() => onConfirm(reason.trim())}>{label}</button>
        <button className="btn btn-link" onClick={() => { setOpen(false); setReason(""); }}>Back</button>
      </div>
    </div>
  );
}

export default function TicketDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data: t, setData, error, loading } = useFetch(`/tickets/${id}/`);
  const [actionError, setActionError] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState(false);

  async function act(path, body, message) {
    setBusy(true); setActionError(""); setOk("");
    try {
      const updated = await post(`/tickets/${id}/${path}/`, body);
      setData((old) => ({ ...updated, duplicates: old?.duplicates }));
      setOk(message);
    } catch (e) {
      setActionError(e.message);
    } finally {
      setBusy(false);
    }
  }

  if (loading && !t) return <p className="muted">Loading…</p>;
  if (error) return <ErrorBox>{error}</ErrorBox>;
  if (!t) return null;

  const role = user.role;
  const s = t.status;
  const back = { client: "/client/tickets", coordinator: "/coordinator/inbox", technician: "/technician/visits", manager: "/manager" }[role];

  return (
    <div className="detail">
      <Link to={back} className="back">← Back</Link>
      <div className="page-head">
        <h1>{t.ticket_no}</h1>
        <div className="badges"><StatusBadge status={s} /> <PriorityBadge priority={t.priority} /> <CoverageBadge coverage={t.coverage} /> <Flags ticket={t} /></div>
      </div>

      <ErrorBox>{actionError}</ErrorBox>
      <OkBox>{ok}</OkBox>
      {role === "coordinator" && t.duplicates?.length > 0 && (
        <WarnBox items={[`Same client and system also has open ticket(s): ${t.duplicates.map((d) => `${d.ticket_no} (${d.status})`).join(", ")}. Cancel one as "Duplicate of …" to merge.`]} />
      )}

      {/* ---- Client: "Is it working now?" (rule 7) ---- */}
      {role === "client" && s === "Fixed" && (
        <div className="card confirm-card">
          <h2>Is it working now?</h2>
          <p className="muted">The technician has marked this as fixed. Your answer closes the ticket or sends it back.</p>
          <div className="actions">
            <button className="btn btn-primary btn-lg" disabled={busy} onClick={() => act("confirm", { working: true }, "Thank you! The ticket is closed.")}>Yes, it works</button>
            <button className="btn btn-secondary btn-lg" disabled={busy} onClick={() => act("confirm", { working: false }, "Sorry about that. We have reopened the ticket.")}>No, still broken</button>
          </div>
        </div>
      )}

      {/* ---- Coordinator actions ---- */}
      {role === "coordinator" && !["Closed", "Cancelled"].includes(s) && (
        <div className="card action-bar">
          {["New", "Reopened", "On Hold", "Assigned", "In Progress"].includes(s) && (
            <Link className="btn btn-primary" to={`/coordinator/assign/${t.id}`}>{t.assigned_to ? "Reassign / change visit" : "Assign technician"}</Link>
          )}
          {["Fixed", "On Hold"].includes(s) && (
            <ReasonAction label="Close ticket" variant="primary" placeholder="Why is it closed?"
              presets={s === "Fixed" ? ["Client confirmed on call"] : ["No response after 7 days", "Client confirmed on call"]}
              onConfirm={(r) => act("close", { reason: r }, "Ticket closed.")} />
          )}
          {["New", "Assigned", "In Progress", "Reopened"].includes(s) && (
            <ReasonAction label="Put on hold" placeholder="e.g. Client not home, called twice"
              presets={["Client not reachable", "Client not home", "Waiting for client to approve charge"]}
              onConfirm={(r) => act("hold", { reason: r }, "Ticket is on hold.")} />
          )}
          {["New", "Assigned", "Reopened", "On Hold"].includes(s) && (
            <ReasonAction label="Cancel" placeholder="e.g. Duplicate of SC-0004"
              presets={[...(t.duplicates || []).map((d) => `Duplicate of ${d.ticket_no}`), "Client withdrew complaint", "Client refused paid charge"]}
              onConfirm={(r) => act("cancel", { reason: r }, "Ticket cancelled.")} />
          )}
          <label className="inline-field">
            Priority
            <select value={t.priority} disabled={busy} onChange={(e) => act("priority", { priority: e.target.value }, "Priority updated; due date moved.")}>
              <option>Urgent</option><option>Normal</option><option>Low</option>
            </select>
          </label>
        </div>
      )}
      {role === "coordinator" && s === "Closed" && (
        <div className="card action-bar">
          <ReasonAction label="Reopen (problem came back)" placeholder="What came back?"
            onConfirm={(r) => act("reopen", { reason: r }, "Reopened and marked Repeat.")} />
        </div>
      )}

      {/* ---- Technician actions (rule 6: can never close) ---- */}
      {role === "technician" && ["Assigned", "In Progress"].includes(s) && (
        <div className="card action-bar">
          {s === "Assigned" && <button className="btn btn-secondary" disabled={busy} onClick={() => act("start", {}, "Marked In Progress.")}>Start work</button>}
          <Link className="btn btn-primary" to={`/technician/visit/${t.id}`}>Fill visit form</Link>
          <ReasonAction label="Client not available" placeholder="What happened?"
            presets={["Client not home", "No access to site"]}
            onConfirm={(r) => act("hold", { reason: r }, "Put on hold. The coordinator will follow up.")} />
        </div>
      )}
      {role === "technician" && s === "Fixed" && <div className="notice notice-ok">Waiting for the client to confirm it is working.</div>}

      <div className="grid-2">
        <section className="card">
          <h2>Complaint</h2>
          <p className="problem">{t.problem}</p>
          <dl className="facts">
            <dt>System</dt><dd>{t.system_label}</dd>
            {role !== "client" && <><dt>Client</dt><dd>{t.client_name}</dd></>}
            {role !== "client" && t.client_phone && <><dt>Phone</dt><dd><a href={`tel:${t.client_phone}`}>{t.client_phone}</a></dd></>}
            {role !== "client" && t.client_address && <><dt>Address</dt><dd>{t.client_address}</dd></>}
            <dt>Reported</dt><dd>{formatDateTime(t.created_at)} by {t.reported_by_name}</dd>
            <dt>Due</dt><dd>{formatDate(t.due_date)}</dd>
            <dt>Technician</dt><dd>{t.assigned_to_name || "Not assigned yet"}</dd>
            <dt>Visit date</dt><dd>{formatDate(t.visit_date)}</dd>
            {t.close_reason && <><dt>{s === "Cancelled" ? "Cancelled" : "Closed"}</dt><dd>{t.close_reason}</dd></>}
          </dl>
        </section>

        <section className="card">
          <h2>History</h2>
          <ol className="timeline">
            {t.history.map((h) => (
              <li key={h.id}>
                <div><StatusBadge status={h.new_status} /> <span className="muted small">{formatDateTime(h.changed_at)}</span></div>
                <div className="small">{h.note || (h.old_status ? `${h.old_status} → ${h.new_status}` : "Created")} · {h.changed_by_name}</div>
              </li>
            ))}
          </ol>
        </section>
      </div>

      {t.visits.length > 0 && (
        <section className="card">
          <h2>Visits</h2>
          {t.visits.map((v) => (
            <div key={v.id} className="visit">
              <div className="muted small">{formatDate(v.visit_date)} · {v.technician_name}</div>
              <p><strong>Found:</strong> {v.problem_found}</p>
              <p><strong>Done:</strong> {v.work_done}</p>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}
