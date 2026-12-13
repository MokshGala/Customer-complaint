import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { HOME_BY_ROLE, useAuth } from "../auth";
import { ErrorBox } from "../components/Notice";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [touched, setTouched] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const emailErr = !email ? "Enter your email." : !EMAIL_RE.test(email) ? "That doesn't look like an email." : "";
  const passErr = !password ? "Enter your password." : "";

  async function signIn(em, pw) {
    setBusy(true);
    setError("");
    try {
      const user = await login(em, pw);
      navigate(HOME_BY_ROLE[user.role], { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function submit(e) {
    e.preventDefault();
    setTouched({ email: true, password: true });
    if (emailErr || passErr) return;
    signIn(email, password);
  }

  return (
    <div className="login-wrap">
      <form className="card login-card" onSubmit={submit} noValidate>
        <div className="login-head">
          <span className="logo big" aria-hidden="true">SC</span>
          <h1>Service Complaints</h1>
          <p className="muted">Sign in with your email</p>
        </div>
        <ErrorBox>{error}</ErrorBox>
        <label className="field">
          <span>Email</span>
          <input type="email" autoComplete="email" value={email} autoFocus
            onChange={(e) => setEmail(e.target.value)} onBlur={() => email && setTouched((t) => ({ ...t, email: true }))}
            aria-invalid={touched.email && !!emailErr} />
          {touched.email && emailErr && <small className="field-error">{emailErr}</small>}
        </label>
        <label className="field">
          <span>Password</span>
          <input type="password" autoComplete="current-password" value={password}
            onChange={(e) => setPassword(e.target.value)} onBlur={() => password && setTouched((t) => ({ ...t, password: true }))}
            aria-invalid={touched.password && !!passErr} />
          {touched.password && passErr && <small className="field-error">{passErr}</small>}
        </label>
        <button className="btn btn-primary btn-block" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        <p className="center muted">New client? <Link to="/signup">Create an account</Link></p>
      </form>

    </div>
  );
}
