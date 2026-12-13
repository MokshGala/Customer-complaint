import { useEffect, useState } from "react";
import { api } from "../api";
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
  const [demo, setDemo] = useState(null);

  // Demo logins (shown only when the server has DEMO_MODE on).
  useEffect(() => { api("/auth/demo/").then(setDemo).catch(() => {}); }, []);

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

  function signInAsDemo(account) {
    setEmail(account.email);
    setPassword(demo.password);
    signIn(account.email, demo.password);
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

      {demo?.accounts?.length > 0 && (
        <section className="card demo-card" aria-label="Demo logins">
          <h2>Demo logins</h2>
          <p className="muted small">Click one to sign in. Every demo password is <code>{demo.password}</code>.</p>
          <ul className="demo-list">
            {demo.accounts.map((a) => (
              <li key={a.email}>
                <button type="button" className="demo-row" disabled={busy} onClick={() => signInAsDemo(a)}>
                  <span className={`demo-role role-${a.role}`}>{a.role}</span>
                  <span className="demo-main">
                    <strong>{a.email}</strong>
                    <span className="muted small">{a.hint}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <p className="muted small">Admin back office: <a href="/admin/">/admin/</a> (sign in there as admin@demo.com).</p>
        </section>
      )}
    </div>
  );
}
