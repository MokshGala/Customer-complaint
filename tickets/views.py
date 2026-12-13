"""Thin JSON views. Every rule is in services.py; these only parse input,
pick the right tickets for the user's role, and format the response."""
from datetime import date

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.models import User

from . import services
from .models import Client, Contract, System, Ticket
from .serializers import (
    ClientSerializer, SystemSerializer, TicketDetailSerializer, TicketListSerializer,
)

S = Ticket.Status


# ------------------------------------------------------------------ helpers

def visible_tickets(user):
    """Client: own tickets. Technician: assigned to them. Coordinator/manager: all."""
    qs = Ticket.objects.select_related("client", "system", "assigned_to", "reported_by")
    if user.is_client:
        profile = getattr(user, "client_profile", None)
        return qs.filter(client=profile) if profile else qs.none()
    if user.is_technician:
        return qs.filter(assigned_to=user)
    if user.is_coordinator or user.is_manager:
        return qs
    return qs.none()


def overdue_q():
    return Q(due_date__lt=timezone.localdate()) & ~Q(status__in=Ticket.NOT_OVERDUE_STATUSES)


def run(action):
    """Call a service function and map its errors to HTTP responses."""
    try:
        ticket = action()
    except services.NotAllowed as e:
        return Response({"detail": str(e)}, status=403)
    except services.ServiceError as e:
        return Response({"detail": str(e)}, status=400)
    ticket.refresh_from_db()
    return Response(TicketDetailSerializer(ticket).data)


def parse_id(value):
    """An integer id from the request, or None (so bad input gives 400, not 500)."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def text(value):
    return value if isinstance(value, str) else ""


def parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def staff_only(user):
    if not (user.is_coordinator or user.is_manager):
        raise PermissionDenied("Staff only.")


# ------------------------------------------------------------ lookup lists

def client_summary(client, today):
    data = ClientSerializer(client).data
    data["coverage_today"] = services.coverage_on(client, today)
    data["has_login"] = client.user_id is not None
    data["open_tickets"] = getattr(client, "open_tickets", None)
    return data


@api_view(["GET"])
def clients(request):
    """Staff list of clients, with today's coverage so missing contracts stand out."""
    staff_only(request.user)
    today = timezone.localdate()
    qs = Client.objects.prefetch_related("systems", "contracts").annotate(
        open_tickets=Count("tickets", filter=~Q(tickets__status__in=[S.CLOSED, S.CANCELLED])),
    )
    return Response([client_summary(c, today) for c in qs])


@api_view(["GET"])
def client_detail(request, pk):
    staff_only(request.user)
    return _client_response(pk)


def _client_response(pk):
    client = get_object_or_404(
        Client.objects.prefetch_related("systems", "contracts").annotate(
            open_tickets=Count("tickets", filter=~Q(tickets__status__in=[S.CLOSED, S.CANCELLED])),
        ), pk=pk,
    )
    data = client_summary(client, timezone.localdate())
    tickets = client.tickets.select_related("system", "assigned_to", "client")[:20]
    data["tickets"] = TicketListSerializer(tickets, many=True).data
    return Response(data)


def _client_action(action):
    try:
        action()
    except services.NotAllowed as e:
        return Response({"detail": str(e)}, status=403)
    except services.ServiceError as e:
        return Response({"detail": str(e)}, status=400)
    return None


@api_view(["POST"])
def client_contracts(request, pk):
    client = get_object_or_404(Client, pk=pk)
    d = request.data
    error = _client_action(lambda: services.add_contract(
        request.user, client, d.get("type"), parse_date(d.get("start_date")), parse_date(d.get("end_date")),
    ))
    return error or _client_response(pk)


@api_view(["DELETE"])
def contract_delete(request, pk):
    contract = get_object_or_404(Contract, pk=pk)
    client_id = contract.client_id
    error = _client_action(lambda: services.remove_contract(request.user, contract))
    return error or _client_response(client_id)


@api_view(["POST"])
def client_systems(request, pk):
    client = get_object_or_404(Client, pk=pk)
    d = request.data
    error = _client_action(lambda: services.add_system(
        request.user, d.get("type"), text(d.get("brand")), parse_date(d.get("installed_date")), client=client,
    ))
    return error or _client_response(pk)


@api_view(["GET", "POST"])
def my_systems(request):
    """Systems the user may report on (client: their own). Clients can add one."""
    user = request.user
    if request.method == "POST":
        try:
            system = services.add_own_system(
                user, request.data.get("type"), text(request.data.get("brand")),
                parse_date(request.data.get("installed_date")),
            )
        except services.NotAllowed as e:
            return Response({"detail": str(e)}, status=403)
        except services.ServiceError as e:
            return Response({"detail": str(e)}, status=400)
        return Response(SystemSerializer(system).data, status=201)
    if user.is_client:
        profile = getattr(user, "client_profile", None)
        qs = System.objects.filter(client=profile) if profile else System.objects.none()
    else:
        staff_only(user)
        qs = System.objects.all()
        client_id = parse_id(request.query_params.get("client"))
        if client_id:
            qs = qs.filter(client_id=client_id)
    return Response(SystemSerializer(qs, many=True).data)


@api_view(["GET"])
def technicians(request):
    staff_only(request.user)
    techs = User.objects.filter(role=User.Role.TECHNICIAN, is_active=True).annotate(
        open_count=Count("assigned_tickets", filter=Q(assigned_tickets__status__in=[S.ASSIGNED, S.IN_PROGRESS])),
    ).order_by("name")
    return Response([{"id": t.id, "name": t.name, "open_count": t.open_count} for t in techs])


# ----------------------------------------------------------------- tickets

@api_view(["GET", "POST"])
def ticket_list(request):
    if request.method == "POST":
        system = System.objects.filter(pk=parse_id(request.data.get("system"))).select_related("client").first()
        if system is None:
            return Response({"detail": "Pick a system."}, status=400)
        try:
            ticket, warnings = services.create_ticket(
                request.user, system, request.data.get("problem"),
                request.data.get("priority") or Ticket.Priority.NORMAL,
            )
        except services.NotAllowed as e:
            return Response({"detail": str(e)}, status=403)
        except services.ServiceError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({"ticket": TicketDetailSerializer(ticket).data, "warnings": warnings}, status=201)

    qs = visible_tickets(request.user)
    p = request.query_params
    if p.get("status"):
        qs = qs.filter(status__in=p["status"].split(","))
    if p.get("coverage"):
        qs = qs.filter(coverage=p["coverage"])
    if p.get("priority"):
        qs = qs.filter(priority=p["priority"])
    if p.get("overdue") == "true":
        qs = qs.filter(overdue_q())
    if p.get("repeat") == "true":
        qs = qs.filter(is_repeat=True)
    if p.get("open") == "true":
        qs = qs.exclude(status__in=[S.CLOSED, S.CANCELLED])
    if p.get("q"):
        q = p["q"]
        qs = qs.filter(Q(ticket_no__icontains=q) | Q(client__name__icontains=q) | Q(problem__icontains=q))
    return Response(TicketListSerializer(qs, many=True).data)


@api_view(["GET"])
def ticket_detail(request, pk):
    ticket = get_object_or_404(
        visible_tickets(request.user).prefetch_related("visits__technician", "history__changed_by"), pk=pk,
    )
    data = TicketDetailSerializer(ticket).data
    if request.user.is_coordinator:
        data["duplicates"] = [
            {"id": t.id, "ticket_no": t.ticket_no, "status": t.status}
            for t in services.open_duplicates(ticket.client, ticket.system, exclude_id=ticket.id)
        ]
    return Response(data)


@api_view(["POST"])
def check(request):
    """Step 2 'Check': coverage + duplicate/repeat warnings before submitting."""
    system = System.objects.filter(pk=parse_id(request.data.get("system"))).select_related("client").first()
    if system is None:
        return Response({"detail": "Pick a system."}, status=400)
    user = request.user
    if user.is_client:
        profile = getattr(user, "client_profile", None)
        if profile is None or system.client_id != profile.id:
            return Response({"detail": "Not your system."}, status=403)
    else:
        staff_only(user)
    return Response(services.check_complaint(system))


def _ticket(request, pk):
    return get_object_or_404(visible_tickets(request.user), pk=pk)


@api_view(["POST"])
def assign(request, pk):
    t = _ticket(request, pk)
    tech = User.objects.filter(pk=parse_id(request.data.get("technician"))).first()
    return run(lambda: services.assign(
        request.user, t, tech, parse_date(request.data.get("visit_date")), request.data.get("priority") or None,
    ))


@api_view(["POST"])
def priority(request, pk):
    t = _ticket(request, pk)
    return run(lambda: services.change_priority(request.user, t, request.data.get("priority")))


@api_view(["POST"])
def start(request, pk):
    t = _ticket(request, pk)
    return run(lambda: services.start_work(request.user, t))


@api_view(["POST"])
def visit(request, pk):
    t = _ticket(request, pk)
    d = request.data
    return run(lambda: services.record_visit(
        request.user, t, text(d.get("problem_found")), text(d.get("work_done")), parse_date(d.get("visit_date")),
    ))


@api_view(["POST"])
def confirm(request, pk):
    t = _ticket(request, pk)
    working = request.data.get("working") in (True, "true", "yes", 1, "1")
    return run(lambda: services.client_confirm(request.user, t, working))


@api_view(["POST"])
def close(request, pk):
    t = _ticket(request, pk)
    return run(lambda: services.coordinator_close(request.user, t, text(request.data.get("reason"))))


@api_view(["POST"])
def hold(request, pk):
    t = _ticket(request, pk)
    return run(lambda: services.put_on_hold(request.user, t, text(request.data.get("reason"))))


@api_view(["POST"])
def cancel(request, pk):
    t = _ticket(request, pk)
    return run(lambda: services.cancel(request.user, t, text(request.data.get("reason"))))


@api_view(["POST"])
def reopen(request, pk):
    t = _ticket(request, pk)
    return run(lambda: services.reopen_closed(request.user, t, text(request.data.get("reason"))))


# --------------------------------------------------------------- dashboard

@api_view(["GET"])
def dashboard(request):
    staff_only(request.user)
    qs = Ticket.objects.all()
    by_status = {s: 0 for s in S.values}
    for row in qs.values("status").annotate(n=Count("id")):
        by_status[row["status"]] = row["n"]

    per_tech = User.objects.filter(role=User.Role.TECHNICIAN).annotate(
        open=Count("assigned_tickets", filter=~Q(assigned_tickets__status__in=[S.CLOSED, S.CANCELLED])),
        fixed=Count("assigned_tickets", filter=Q(assigned_tickets__status__in=[S.FIXED, S.CLOSED])),
        overdue=Count("assigned_tickets", filter=Q(assigned_tickets__due_date__lt=timezone.localdate())
                      & ~Q(assigned_tickets__status__in=Ticket.NOT_OVERDUE_STATUSES)),
    ).order_by("name")

    overdue = qs.filter(overdue_q()).select_related("client", "system", "assigned_to")
    repeat = qs.filter(is_repeat=True).select_related("client", "system", "assigned_to")
    return Response({
        "total": qs.count(),
        "open": qs.exclude(status__in=[S.CLOSED, S.CANCELLED]).count(),
        "by_status": by_status,
        "by_coverage": {r["coverage"]: r["n"] for r in qs.values("coverage").annotate(n=Count("id"))},
        "overdue": TicketListSerializer(overdue, many=True).data,
        "repeat": TicketListSerializer(repeat, many=True).data,
        "per_technician": [
            {"id": t.id, "name": t.name, "open": t.open, "fixed": t.fixed, "overdue": t.overdue}
            for t in per_tech
        ],
    })
