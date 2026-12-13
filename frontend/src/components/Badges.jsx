const slug = (s) => String(s).toLowerCase().replace(/\s+/g, "-");

export const StatusBadge = ({ status }) => <span className={`badge status-${slug(status)}`}>{status}</span>;
export const PriorityBadge = ({ priority }) => <span className={`badge prio-${slug(priority)}`}>{priority}</span>;
export const CoverageBadge = ({ coverage }) => <span className={`badge cov-${slug(coverage)}`}>{coverage}</span>;

export function Flags({ ticket }) {
  return (
    <>
      {ticket.is_overdue && <span className="badge overdue">Overdue</span>}
      {ticket.is_repeat && <span className="badge repeat">Repeat</span>}
    </>
  );
}

export function formatDate(d) {
  if (!d) return "—";
  const date = new Date(d.length === 10 ? `${d}T00:00:00` : d);
  return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export function formatDateTime(d) {
  if (!d) return "—";
  return new Date(d).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
