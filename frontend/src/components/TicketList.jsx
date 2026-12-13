import { Link } from "react-router-dom";
import { CoverageBadge, Flags, PriorityBadge, StatusBadge, formatDate } from "./Badges";

// A table on wide screens that turns into stacked cards on phones (CSS only).
export default function TicketList({ tickets, linkTo = (t) => `/tickets/${t.id}`, showClient = true, showTech = true, empty }) {
  if (!tickets.length) return <div className="card empty">{empty || "No tickets here."}</div>;
  return (
    <div className="table-wrap">
      <table className="tickets">
        <thead>
          <tr>
            <th>Ticket</th>
            {showClient && <th>Client</th>}
            <th>System &amp; problem</th>
            <th>Priority</th>
            <th>Coverage</th>
            <th>Status</th>
            {showTech && <th>Technician</th>}
            <th>Due</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((t) => (
            <tr key={t.id} className={t.is_overdue ? "row-overdue" : ""}>
              <td data-label="Ticket"><div>
                <Link to={linkTo(t)} className="ticket-no">{t.ticket_no}</Link>
              </div></td>
              {showClient && <td data-label="Client"><div>{t.client_name}</div></td>}
              <td data-label="Problem"><div>
                <div className="sys">{t.system_label}</div>
                <div className="muted clamp">{t.problem}</div>
              </div></td>
              <td data-label="Priority"><div><PriorityBadge priority={t.priority} /></div></td>
              <td data-label="Coverage"><div><CoverageBadge coverage={t.coverage} /></div></td>
              <td data-label="Status"><div><StatusBadge status={t.status} /> <Flags ticket={t} /></div></td>
              {showTech && <td data-label="Technician"><div>{t.assigned_to_name || <span className="muted">Unassigned</span>}</div></td>}
              <td data-label="Due"><div>{formatDate(t.due_date)}</div></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
