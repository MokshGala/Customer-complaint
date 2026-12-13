import { Navigate, Route, Routes } from "react-router-dom";
import { HOME_BY_ROLE, useAuth } from "./auth";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import MyTickets from "./pages/MyTickets";
import NewComplaint from "./pages/NewComplaint";
import TicketDetail from "./pages/TicketDetail";
import Inbox from "./pages/Inbox";
import Assign from "./pages/Assign";
import MyVisits from "./pages/MyVisits";
import VisitForm from "./pages/VisitForm";
import Dashboard from "./pages/Dashboard";
import Clients from "./pages/Clients";
import ClientDetail from "./pages/ClientDetail";

// Only lets users with one of `roles` in; others go to their own home page.
function RequireRole({ roles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted center pad">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to={HOME_BY_ROLE[user.role]} replace />;
  return children;
}

export default function App() {
  const { user, loading } = useAuth();
  const home = user ? HOME_BY_ROLE[user.role] : "/login";

  return (
    <Routes>
      <Route path="/login" element={!loading && user ? <Navigate to={home} replace /> : <Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route element={<RequireRole><Layout /></RequireRole>}>
        <Route index element={<Navigate to={home} replace />} />

        <Route path="client/tickets" element={<RequireRole roles={["client"]}><MyTickets /></RequireRole>} />
        <Route path="client/new" element={<RequireRole roles={["client"]}><NewComplaint /></RequireRole>} />

        <Route path="coordinator/inbox" element={<RequireRole roles={["coordinator"]}><Inbox /></RequireRole>} />
        <Route path="coordinator/new" element={<RequireRole roles={["coordinator"]}><NewComplaint onBehalf /></RequireRole>} />
        <Route path="coordinator/clients" element={<RequireRole roles={["coordinator"]}><Clients /></RequireRole>} />
        <Route path="coordinator/clients/:id" element={<RequireRole roles={["coordinator"]}><ClientDetail /></RequireRole>} />
        <Route path="coordinator/assign/:id" element={<RequireRole roles={["coordinator"]}><Assign /></RequireRole>} />

        <Route path="technician/visits" element={<RequireRole roles={["technician"]}><MyVisits /></RequireRole>} />
        <Route path="technician/visit/:id" element={<RequireRole roles={["technician"]}><VisitForm /></RequireRole>} />

        <Route path="manager" element={<RequireRole roles={["manager", "coordinator"]}><Dashboard /></RequireRole>} />

        <Route path="tickets/:id" element={<TicketDetail />} />
        <Route path="*" element={<Navigate to={home} replace />} />
      </Route>
    </Routes>
  );
}
