import { useState } from "react";
import { post } from "../api";
import { ErrorBox } from "./Notice";
import { todayISO } from "../dates";

export const SYSTEM_TYPES = [
  ["lighting", "Lighting"], ["home_theatre", "Home theatre"], ["audio", "Audio"], ["curtains", "Motorised curtains"],
];

// Add a system: a client for themselves, or a coordinator for a client (pass `path`).
export default function AddSystemForm({ onAdded, onCancel, path = "/systems/", note }) {
  const [type, setType] = useState("");
  const [brand, setBrand] = useState("");
  const [installed, setInstalled] = useState("");
  const [touched, setTouched] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const today = todayISO();
  const errors = {
    type: !type ? "Pick the type of system." : "",
    installed: !installed ? "Enter roughly when it was installed." : installed > today ? "This date is in the future." : "",
  };

  async function save() {
    setTouched(true);
    if (errors.type || errors.installed) return;
    setBusy(true); setError("");
    try {
      onAdded(await post(path, { type, brand: brand.trim(), installed_date: installed }));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="reason-box add-system">
      <strong>Add a system</strong>
      <ErrorBox>{error}</ErrorBox>
      <div className="seg wrap">
        {SYSTEM_TYPES.map(([v, label]) => (
          <label key={v} className={type === v ? "selected" : ""}>
            <input type="radio" name="newtype" checked={type === v} onChange={() => setType(v)} /> {label}
          </label>
        ))}
      </div>
      {touched && errors.type && <small className="field-error">{errors.type}</small>}
      <label className="field"><span>Brand (if you know it)</span>
        <input value={brand} placeholder="e.g. Lutron, Sonos, Somfy" onChange={(e) => setBrand(e.target.value)} />
      </label>
      <label className="field"><span>Installed on (roughly)</span>
        <input type="date" max={today} value={installed} onChange={(e) => setInstalled(e.target.value)} />
        {(touched || installed) && errors.installed && <small className="field-error">{errors.installed}</small>}
      </label>
      <small className="muted">{note ?? "Our team will add your warranty or AMC details. Until then, visits show as Paid."}</small>
      <div className="actions">
        <button type="button" className="btn btn-primary" disabled={busy} onClick={save}>{busy ? "Saving…" : "Save system"}</button>
        {onCancel && <button type="button" className="btn btn-link" onClick={onCancel}>Cancel</button>}
      </div>
    </div>
  );
}
