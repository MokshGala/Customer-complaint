import { useRef, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { HOME_BY_ROLE, useAuth } from "../auth";
import { ErrorBox } from "../components/Notice";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function validate(f) {
  return {
    name: f.name.trim().length < 2 ? "Enter your full name." : "",
    email: !EMAIL_RE.test(f.email.trim()) ? "Enter a valid email." : "",
    phone: f.phone.replace(/\D/g, "").length < 10 ? "Enter a phone number with at least 10 digits." : "",
    address: f.address.trim().length < 5 ? "Enter the address where your system is installed." : "",
    password: f.password.length < 8 ? "Use at least 8 characters."
      : /^\d+$/.test(f.password) ? "Use letters as well as numbers." : "",
    confirm: f.confirm !== f.password ? "Passwords do not match." : "",
  };
}

export default function Signup() {
  const { signup, user, loading } = useAuth();
  const justSignedUp = useRef(false);
  const [f, setF] = useState({ name: "", email: "", phone: "", address: "", password: "", confirm: "" });
  const [touched, setTouched] = useState({});
  const [serverErrors, setServerErrors] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const errors = validate(f);
  const show = (k) => (touched[k] && errors[k]) || serverErrors[k];

  const field = (k) => ({
    value: f[k],
    onChange: (e) => { setF((x) => ({ ...x, [k]: e.target.value })); setServerErrors((s) => ({ ...s, [k]: "" })); },
    // Empty fields are flagged on submit, not on blur, so clicking a link doesn't shift the layout.
    onBlur: () => f[k] && setTouched((t) => ({ ...t, [k]: true })),
    "aria-invalid": !!show(k),
  });

  async function submit(e) {
    e.preventDefault();
    setTouched({ name: true, email: true, phone: true, address: true, password: true, confirm: true });
    if (Object.values(errors).some(Boolean)) return;
    setBusy(true); setError("");
    try {
      const { confirm, ...body } = f;
      justSignedUp.current = true;
      await signup(body);
    } catch (err) {
      justSignedUp.current = false;
      setServerErrors(err.fields || {});
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  // New clients go straight to adding their system; anyone already logged in goes home.
  if (!loading && user) {
    return <Navigate to={justSignedUp.current ? "/client/new?welcome=1" : HOME_BY_ROLE[user.role]} replace />;
  }

  const Err = ({ k }) => (show(k) ? <small className="field-error">{show(k)}</small> : null);

  return (
    <div className="login-wrap">
      <form className="card login-card signup-card" onSubmit={submit} noValidate>
        <div className="login-head">
          <span className="logo big" aria-hidden="true">SC</span>
          <h1>Create your account</h1>
          <p className="muted">For clients, to report and track service problems.</p>
        </div>
        <ErrorBox>{error}</ErrorBox>
        <label className="field"><span>Full name</span><input autoComplete="name" autoFocus {...field("name")} /><Err k="name" /></label>
        <label className="field"><span>Email</span><input type="email" autoComplete="email" {...field("email")} /><Err k="email" /></label>
        <label className="field"><span>Phone</span><input type="tel" autoComplete="tel" placeholder="+91 98xxx xxxxx" {...field("phone")} /><Err k="phone" /></label>
        <label className="field"><span>Address of the installation</span><textarea rows={2} autoComplete="street-address" {...field("address")} /><Err k="address" /></label>
        <label className="field"><span>Password</span><input type="password" autoComplete="new-password" {...field("password")} /><Err k="password" /></label>
        <label className="field"><span>Confirm password</span><input type="password" autoComplete="new-password" {...field("confirm")} /><Err k="confirm" /></label>
        <button className="btn btn-primary btn-block" disabled={busy}>{busy ? "Creating account…" : "Create account"}</button>
        <p className="center muted">Already have an account? <Link to="/login">Sign in</Link></p>
      </form>
    </div>
  );
}
