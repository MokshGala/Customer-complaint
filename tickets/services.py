"""All business rules for tickets live here, not in the views.

Views call these functions and turn ServiceError into a 400 response and
NotAllowed into a 403 response.
"""
import uuid
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Contract, Ticket, TicketHistory, Visit

S = Ticket.Status


class ServiceError(Exception):
    """The request breaks a business rule (bad status change, missing field...)."""


class NotAllowed(Exception):
    """The user's role may not do this."""


# ---------------------------------------------------------------- status rules

# Rule 9: only these status changes are valid. A same-status entry
# (e.g. Assigned -> Assigned) is a reassignment.
ALLOWED_TRANSITIONS = {
    S.NEW: {S.ASSIGNED, S.ON_HOLD, S.CANCELLED},
    S.ASSIGNED: {S.ASSIGNED, S.IN_PROGRESS, S.ON_HOLD, S.CANCELLED},
    S.IN_PROGRESS: {S.ASSIGNED, S.FIXED, S.ON_HOLD},
    S.FIXED: {S.CLOSED, S.REOPENED},
    S.REOPENED: {S.ASSIGNED, S.ON_HOLD, S.CANCELLED},
    S.ON_HOLD: {S.ASSIGNED, S.CLOSED, S.CANCELLED},
    S.CLOSED: {S.REOPENED},
    S.CANCELLED: set(),
}

# Rule 3: days until due, by priority.
DUE_DAYS = {
    Ticket.Priority.URGENT: 0,
    Ticket.Priority.NORMAL: 2,
    Ticket.Priority.LOW: 7,
}

REPEAT_WINDOW_DAYS = 30
PROBLEM_MAX_LENGTH = 2000


def can_transition(old, new):
    return new in ALLOWED_TRANSITIONS.get(old, set())


def _change_status(ticket, new_status, user, note=""):
    """The only place a ticket's status is changed. Always writes history."""
    old = ticket.status
    # Lock the row and make sure nobody changed the ticket since this request
    # loaded it (e.g. the client confirmed while the coordinator was closing it).
    current = Ticket.objects.select_for_update().values_list("status", flat=True).get(pk=ticket.pk)
    if current != old:
        raise ServiceError(f"This ticket was just changed to {current} by someone else. Reload and try again.")
    if not can_transition(old, new_status):
        raise ServiceError(f"A ticket cannot go from {old} to {new_status}.")
    ticket.status = new_status
    ticket.save()
    TicketHistory.objects.create(
        ticket=ticket, changed_by=user, old_status=old, new_status=new_status, note=note[:255],
    )
    return ticket


def _require_role(user, *roles):
    if user.role not in roles:
        raise NotAllowed("Your role cannot do this.")


# -------------------------------------------------------------- coverage etc.

def coverage_on(client, day):
    """Rule 1: Warranty or AMC if a contract is active on `day`, else Paid.

    If both are active, Warranty wins (it is free and comes first).
    """
    active = {c.type for c in client.contracts.all() if c.is_active_on(day)}
    if Contract.Type.WARRANTY in active:
        return Ticket.Coverage.WARRANTY
    if Contract.Type.AMC in active:
        return Ticket.Coverage.AMC
    return Ticket.Coverage.PAID


def due_date_for(priority, from_day):
    return from_day + timedelta(days=DUE_DAYS[priority])


def open_duplicates(client, system, exclude_id=None):
    """Rule 4: open tickets for the same client and system."""
    qs = Ticket.objects.filter(client=client, system=system, status__in=[
        S.NEW, S.ASSIGNED, S.IN_PROGRESS, S.FIXED, S.ON_HOLD, S.REOPENED,
    ])
    if exclude_id:
        qs = qs.exclude(id=exclude_id)
    return qs


def is_repeat_for(system, day):
    """Rule 4: the same system had a ticket closed in the last 30 days."""
    since = day - timedelta(days=REPEAT_WINDOW_DAYS)
    return Ticket.objects.filter(
        system=system, status=S.CLOSED, closed_at__date__gte=since,
    ).exists()


def check_complaint(system, day=None):
    """What the form shows before submitting: coverage, duplicate and repeat warnings."""
    day = day or timezone.localdate()
    dups = open_duplicates(system.client, system)
    return {
        "coverage": coverage_on(system.client, day),
        "duplicates": [{"id": t.id, "ticket_no": t.ticket_no, "status": t.status} for t in dups],
        "is_repeat": is_repeat_for(system, day),
    }


# -------------------------------------------------------------------- actions

@transaction.atomic
def create_ticket(user, system, problem, priority=Ticket.Priority.NORMAL):
    """Step 1 + 2: report a complaint. Returns (ticket, warnings)."""
    problem = (problem if isinstance(problem, str) else "").strip()
    if not problem:
        raise ServiceError("Please describe the problem.")
    if len(problem) > PROBLEM_MAX_LENGTH:
        raise ServiceError(f"Please keep the description under {PROBLEM_MAX_LENGTH} characters.")
    if not isinstance(priority, str) or priority not in DUE_DAYS:
        raise ServiceError("Priority must be Urgent, Normal or Low.")

    # Rule 2: clients only on their own systems; coordinators for anyone.
    if user.is_client:
        client = getattr(user, "client_profile", None)
        if client is None or system.client_id != client.id:
            raise NotAllowed("You can only report problems on your own systems.")
    elif not user.is_coordinator:
        raise NotAllowed("Only clients and coordinators can report complaints.")

    client = system.client
    today = timezone.localdate()
    dups = list(open_duplicates(client, system))

    ticket = Ticket.objects.create(
        ticket_no=f"TMP-{uuid.uuid4().hex[:12]}",
        client=client,
        system=system,
        problem=problem,
        priority=priority,
        coverage=coverage_on(client, today),
        status=S.NEW,
        reported_by=user,
        due_date=due_date_for(priority, today),
        is_repeat=is_repeat_for(system, today),
    )
    ticket.ticket_no = f"SC-{ticket.id:04d}"
    ticket.save(update_fields=["ticket_no"])
    TicketHistory.objects.create(
        ticket=ticket, changed_by=user, old_status="", new_status=S.NEW,
        note="Reported by staff on behalf of client" if user.is_coordinator else "Reported by client",
    )

    warnings = []
    if dups:
        warnings.append(
            "This system already has an open ticket: " + ", ".join(t.ticket_no for t in dups)
            + ". The coordinator may merge them."
        )
    if ticket.is_repeat:
        warnings.append("This system had a ticket closed in the last 30 days (marked Repeat).")
    if ticket.coverage == Ticket.Coverage.PAID:
        warnings.append("No active Warranty or AMC: this will be a Paid visit.")
    return ticket, warnings


@transaction.atomic
def change_priority(user, ticket, priority):
    """Rule 3: the coordinator can change the priority; due date follows it."""
    _require_role(user, user.Role.COORDINATOR)
    if not isinstance(priority, str) or priority not in DUE_DAYS:
        raise ServiceError("Priority must be Urgent, Normal or Low.")
    if ticket.status in (S.CLOSED, S.CANCELLED):
        raise ServiceError("This ticket is finished.")
    if priority == ticket.priority:
        return ticket
    old = ticket.priority
    ticket.priority = priority
    ticket.due_date = due_date_for(priority, timezone.localdate(ticket.created_at))
    ticket.save()
    TicketHistory.objects.create(
        ticket=ticket, changed_by=user, old_status=ticket.status, new_status=ticket.status,
        note=f"Priority {old} → {priority}",
    )
    return ticket


@transaction.atomic
def assign(user, ticket, technician, visit_date, priority=None):
    """Rule 5: only a coordinator assigns a technician + visit date → Assigned."""
    _require_role(user, user.Role.COORDINATOR)
    if technician is None or not technician.is_technician or not technician.is_active:
        raise ServiceError("Pick an active technician.")
    if visit_date is None:
        raise ServiceError("Pick a visit date.")
    if visit_date < timezone.localdate():
        raise ServiceError("The visit date cannot be in the past.")
    if priority:
        change_priority(user, ticket, priority)

    reassign = ticket.status in (S.ASSIGNED, S.IN_PROGRESS)
    ticket.assigned_to = technician
    ticket.visit_date = visit_date
    note = f"{'Reassigned' if reassign else 'Assigned'} to {technician.name}, visit {visit_date:%d %b %Y}"
    return _change_status(ticket, S.ASSIGNED, user, note)


def _require_own_technician(user, ticket):
    _require_role(user, user.Role.TECHNICIAN)
    if ticket.assigned_to_id != user.id:
        raise NotAllowed("This ticket is not assigned to you.")


@transaction.atomic
def start_work(user, ticket):
    """Rule 6: the assigned technician starts the visit → In Progress."""
    _require_own_technician(user, ticket)
    return _change_status(ticket, S.IN_PROGRESS, user, "Technician started work")


@transaction.atomic
def record_visit(user, ticket, problem_found, work_done, visit_date=None):
    """Rule 6: the technician fills the visit form → Fixed. Never Closed."""
    _require_own_technician(user, ticket)
    problem_found = (problem_found or "").strip()
    work_done = (work_done or "").strip()
    if not problem_found or not work_done:
        raise ServiceError("Fill in what was wrong and what was done.")
    if ticket.status == S.ASSIGNED:
        # Allow filling the form straight away: record the start first so
        # history still shows Assigned → In Progress → Fixed.
        _change_status(ticket, S.IN_PROGRESS, user, "Technician started work")
    if ticket.status != S.IN_PROGRESS:
        raise ServiceError(f"A ticket cannot go from {ticket.status} to {S.FIXED}.")
    Visit.objects.create(
        ticket=ticket, technician=user, visit_date=visit_date or timezone.localdate(),
        problem_found=problem_found, work_done=work_done,
    )
    return _change_status(ticket, S.FIXED, user, "Technician marked fixed; waiting for client")


@transaction.atomic
def client_confirm(user, ticket, working):
    """Rule 7: client answers "Is it working now?" Yes → Closed, No → Reopened."""
    _require_role(user, user.Role.CLIENT)
    client = getattr(user, "client_profile", None)
    if client is None or ticket.client_id != client.id:
        raise NotAllowed("This is not your ticket.")
    if ticket.status != S.FIXED:
        raise ServiceError("You can confirm only once the technician has marked it fixed.")
    if working:
        ticket.client_confirmed = True
        ticket.closed_at = timezone.now()
        ticket.close_reason = "Client confirmed it is working"
        return _change_status(ticket, S.CLOSED, user, ticket.close_reason)
    ticket.client_confirmed = False
    return _change_status(ticket, S.REOPENED, user, "Client says it is still not working")


@transaction.atomic
def coordinator_close(user, ticket, reason):
    """Rule 7: coordinator closes after calling the client (or "No response")."""
    _require_role(user, user.Role.COORDINATOR)
    reason = (reason or "").strip()
    if not reason:
        raise ServiceError("Give a reason, e.g. 'Client confirmed on call'.")
    ticket.closed_at = timezone.now()
    ticket.close_reason = reason[:255]
    return _change_status(ticket, S.CLOSED, user, reason)


@transaction.atomic
def put_on_hold(user, ticket, reason):
    _require_role(user, user.Role.COORDINATOR, user.Role.TECHNICIAN)
    if user.is_technician:
        _require_own_technician(user, ticket)
    reason = (reason or "").strip()
    if not reason:
        raise ServiceError("Say why it is on hold, e.g. 'Client not home'.")
    return _change_status(ticket, S.ON_HOLD, user, reason)


@transaction.atomic
def cancel(user, ticket, reason):
    _require_role(user, user.Role.COORDINATOR)
    reason = (reason or "").strip()
    if not reason:
        raise ServiceError("Give a reason, e.g. 'Duplicate of SC-0004'.")
    ticket.close_reason = reason[:255]
    return _change_status(ticket, S.CANCELLED, user, reason)


@transaction.atomic
def reopen_closed(user, ticket, reason):
    """Problem came back after closing: coordinator reopens and marks Repeat."""
    _require_role(user, user.Role.COORDINATOR)
    if ticket.status != S.CLOSED:
        raise ServiceError("Only a closed ticket can be reopened here.")
    ticket.is_repeat = True
    ticket.client_confirmed = False
    ticket.closed_at = None
    ticket.close_reason = ""
    return _change_status(ticket, S.REOPENED, user, (reason or "Problem came back").strip())



# ------------------------------------------------------ clients: systems etc.

def _client_for(user, client):
    """Clients may only touch their own record; coordinators any record."""
    if user.is_coordinator:
        if client is None:
            raise ServiceError("Pick a client.")
        return client
    if user.is_client:
        own = getattr(user, "client_profile", None)
        if own is None:
            raise NotAllowed("Your login is not linked to a client record.")
        if client is not None and client.id != own.id:
            raise NotAllowed("You can only add systems to your own account.")
        return own
    raise NotAllowed("Your role cannot do this.")


@transaction.atomic
def add_system(user, type_, brand, installed_date, client=None):
    """A client adds one of their own systems, or a coordinator adds one for a client.

    Warranty/AMC is not set here: that is a contract, which only staff record.
    """
    from .models import System

    client = _client_for(user, client)
    if type_ not in System.Type.values:
        raise ServiceError("Pick the type of system.")
    if installed_date is None:
        raise ServiceError("Enter roughly when it was installed.")
    if installed_date > timezone.localdate():
        raise ServiceError("The installation date cannot be in the future.")
    return System.objects.create(
        client=client, type=type_, brand=(brand or "").strip()[:100], installed_date=installed_date,
    )


def add_own_system(user, type_, brand, installed_date):
    _require_role(user, user.Role.CLIENT)
    return add_system(user, type_, brand, installed_date)


def default_contract_end(start):
    """Warranty and AMC both run 12 months: start + 1 year - 1 day."""
    try:
        anniversary = start.replace(year=start.year + 1)
    except ValueError:  # 29 Feb
        anniversary = start.replace(year=start.year + 1, day=28)
    return anniversary - timedelta(days=1)


@transaction.atomic
def add_contract(user, client, type_, start_date, end_date=None):
    """Coordinator records a Warranty or AMC for a client.

    Existing tickets keep their coverage (rule 1): this only affects
    complaints reported from now on.
    """
    _require_role(user, user.Role.COORDINATOR)
    if type_ not in Contract.Type.values:
        raise ServiceError("Pick Warranty or AMC.")
    if start_date is None:
        raise ServiceError("Enter the start date.")
    end_date = end_date or default_contract_end(start_date)
    if end_date < start_date:
        raise ServiceError("The end date must be after the start date.")
    overlap = client.contracts.filter(type=type_, start_date__lte=end_date, end_date__gte=start_date).first()
    if overlap:
        raise ServiceError(
            f"This client already has a {type_} from {overlap.start_date:%d %b %Y} to "
            f"{overlap.end_date:%d %b %Y} that overlaps these dates."
        )
    return Contract.objects.create(client=client, type=type_, start_date=start_date, end_date=end_date)


@transaction.atomic
def remove_contract(user, contract):
    """Coordinator removes a contract entered by mistake. Tickets keep their coverage."""
    _require_role(user, user.Role.COORDINATOR)
    contract.delete()
