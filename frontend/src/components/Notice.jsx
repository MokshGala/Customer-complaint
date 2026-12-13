export function ErrorBox({ children }) {
  return children ? <div className="notice notice-error" role="alert">{children}</div> : null;
}

export function WarnBox({ items }) {
  if (!items?.length) return null;
  return (
    <div className="notice notice-warn" role="status">
      {items.map((w) => <div key={w}>⚠ {w}</div>)}
    </div>
  );
}

export function OkBox({ children }) {
  return children ? <div className="notice notice-ok" role="status">{children}</div> : null;
}
