import { Link } from "react-router-dom";
import TicketList from "../components/TicketList";
import { ErrorBox } from "../components/Notice";
import useFetch from "../components/useFetch";

export default function MyTickets() {
  const { data, error, loading } = useFetch("/tickets/");
  const tickets = data || [];
  const waiting = tickets.filter((t) => t.status === "Fixed");

  return (
    <>
      <div className="page-head">
        <h1>My tickets</h1>
        <Link to="/client/new" className="btn btn-primary">+ Report a problem</Link>
      </div>
      <ErrorBox>{error}</ErrorBox>
      {waiting.length > 0 && (
        <div className="notice notice-warn">
          <strong>Please confirm:</strong> the technician says {waiting.map((t, i) => (
            <span key={t.id}>{i > 0 && ", "}<Link to={`/tickets/${t.id}`}>{t.ticket_no}</Link></span>
          ))} {waiting.length === 1 ? "is" : "are"} fixed. Is it working now?
        </div>
      )}
      {loading && !data ? <p className="muted">Loading…</p> : (
        <TicketList tickets={tickets} showClient={false} empty="You have not reported any problems yet." />
      )}
    </>
  );
}
