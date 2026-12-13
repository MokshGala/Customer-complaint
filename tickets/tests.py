from datetime import date, timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User

from . import services
from .models import Client, Contract, System, Ticket, TicketHistory

S = Ticket.Status


class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.coord = User.objects.create_user("coord@x.com", "pass1234", name="Coord", role="coordinator")
        self.tech = User.objects.create_user("tech@x.com", "pass1234", name="Tech", role="technician")
        self.tech2 = User.objects.create_user("tech2@x.com", "pass1234", name="Tech Two", role="technician")
        self.manager = User.objects.create_user("mgr@x.com", "pass1234", name="Mgr", role="manager")
        self.client_user = User.objects.create_user("c@x.com", "pass1234", name="Client", role="client")
        self.client_rec = Client.objects.create(name="Client", email="c@x.com", user=self.client_user)
        self.system = System.objects.create(
            client=self.client_rec, type="lighting", brand="Lutron", installed_date=self.today - timedelta(days=100),
        )
        other_user = User.objects.create_user("o@x.com", "pass1234", name="Other", role="client")
        self.other = Client.objects.create(name="Other", email="o@x.com", user=other_user)
        self.other_system = System.objects.create(
            client=self.other, type="audio", brand="Sonos", installed_date=self.today,
        )

    def new_ticket(self, user=None, system=None, priority="Normal"):
        t, _ = services.create_ticket(user or self.client_user, system or self.system, "Lights flicker", priority)
        return t


class CoverageRuleTests(Base):
    def test_paid_when_no_contract(self):
        self.assertEqual(self.new_ticket().coverage, "Paid")

    def test_warranty_when_active(self):
        Contract.objects.create(client=self.client_rec, type="Warranty",
                                start_date=self.today - timedelta(days=10), end_date=self.today + timedelta(days=10))
        self.assertEqual(self.new_ticket().coverage, "Warranty")

    def test_amc_when_warranty_expired(self):
        Contract.objects.create(client=self.client_rec, type="Warranty",
                                start_date=self.today - timedelta(days=400), end_date=self.today - timedelta(days=35))
        Contract.objects.create(client=self.client_rec, type="AMC",
                                start_date=self.today - timedelta(days=34), end_date=self.today + timedelta(days=330))
        self.assertEqual(self.new_ticket().coverage, "AMC")

    def test_contract_ending_today_still_counts(self):
        Contract.objects.create(client=self.client_rec, type="AMC",
                                start_date=self.today - timedelta(days=365), end_date=self.today)
        self.assertEqual(self.new_ticket().coverage, "AMC")

    def test_expired_amc_means_paid(self):
        Contract.objects.create(client=self.client_rec, type="AMC",
                                start_date=self.today - timedelta(days=400), end_date=self.today - timedelta(days=1))
        self.assertEqual(self.new_ticket().coverage, "Paid")

    def test_coverage_never_recomputed(self):
        c = Contract.objects.create(client=self.client_rec, type="Warranty",
                                    start_date=self.today - timedelta(days=10), end_date=self.today + timedelta(days=1))
        t = self.new_ticket()
        c.end_date = self.today - timedelta(days=5)  # contract later ends / is corrected
        c.save()
        t.refresh_from_db()
        t.save()
        self.assertEqual(Ticket.objects.get(pk=t.pk).coverage, "Warranty")

    def test_coverage_uses_report_day_even_if_contract_ends_later(self):
        Contract.objects.create(client=self.client_rec, type="Warranty",
                                start_date=self.today - timedelta(days=10), end_date=self.today)
        t = self.new_ticket()
        later = self.today + timedelta(days=5)
        with mock.patch("django.utils.timezone.localdate", return_value=later):
            services.assign(self.coord, t, self.tech, later)
        t.refresh_from_db()
        self.assertEqual(t.coverage, "Warranty")


class CreateRuleTests(Base):
    def test_ticket_number_format(self):
        t = self.new_ticket()
        self.assertRegex(t.ticket_no, r"^SC-\d{4}$")

    def test_client_cannot_report_on_other_clients_system(self):
        with self.assertRaises(services.NotAllowed):
            self.new_ticket(system=self.other_system)

    def test_coordinator_can_report_for_any_client(self):
        t = self.new_ticket(user=self.coord, system=self.other_system)
        self.assertEqual(t.client, self.other)
        self.assertEqual(t.reported_by, self.coord)

    def test_technician_cannot_report(self):
        with self.assertRaises(services.NotAllowed):
            self.new_ticket(user=self.tech)

    def test_due_dates(self):
        self.assertEqual(self.new_ticket(priority="Urgent").due_date, self.today)
        self.assertEqual(self.new_ticket(priority="Normal").due_date, self.today + timedelta(days=2))
        self.assertEqual(self.new_ticket(priority="Low").due_date, self.today + timedelta(days=7))

    def test_coordinator_changes_priority_moves_due_date(self):
        t = self.new_ticket(priority="Low")
        services.change_priority(self.coord, t, "Urgent")
        self.assertEqual(t.due_date, self.today)
        with self.assertRaises(services.NotAllowed):
            services.change_priority(self.client_user, t, "Low")

    def test_duplicate_warning(self):
        self.new_ticket()
        _, warnings = services.create_ticket(self.client_user, self.system, "Again", "Normal")
        self.assertTrue(any("already has an open ticket" in w for w in warnings))

    def test_repeat_flag_within_30_days(self):
        t = self.new_ticket()
        Ticket.objects.filter(pk=t.pk).update(status=S.CLOSED, closed_at=timezone.now() - timedelta(days=10))
        self.assertTrue(self.new_ticket().is_repeat)

    def test_not_repeat_after_30_days(self):
        t = self.new_ticket()
        Ticket.objects.filter(pk=t.pk).update(status=S.CLOSED, closed_at=timezone.now() - timedelta(days=40))
        self.assertFalse(self.new_ticket().is_repeat)


class StatusChangeTests(Base):
    def test_full_happy_path_and_history(self):
        t = self.new_ticket()
        services.assign(self.coord, t, self.tech, self.today)
        services.start_work(self.tech, t)
        services.record_visit(self.tech, t, "Loose wire", "Re-terminated dimmer")
        self.assertEqual(t.status, S.FIXED)
        services.client_confirm(self.client_user, t, working=True)
        t.refresh_from_db()
        self.assertEqual(t.status, S.CLOSED)
        self.assertTrue(t.client_confirmed)
        self.assertIsNotNone(t.closed_at)
        steps = list(TicketHistory.objects.filter(ticket=t).values_list("old_status", "new_status"))
        self.assertEqual(steps, [
            ("", "New"), ("New", "Assigned"), ("Assigned", "In Progress"),
            ("In Progress", "Fixed"), ("Fixed", "Closed"),
        ])

    def test_client_says_not_working_reopens(self):
        t = self.new_ticket()
        services.assign(self.coord, t, self.tech, self.today)
        services.record_visit(self.tech, t, "x", "y")
        services.client_confirm(self.client_user, t, working=False)
        self.assertEqual(t.status, S.REOPENED)
        services.assign(self.coord, t, self.tech2, self.today)
        self.assertEqual(t.status, S.ASSIGNED)

    def test_only_coordinator_assigns(self):
        t = self.new_ticket()
        for u in (self.client_user, self.tech, self.manager):
            with self.assertRaises(services.NotAllowed):
                services.assign(u, t, self.tech, self.today)

    def test_assign_needs_technician_and_date(self):
        t = self.new_ticket()
        with self.assertRaises(services.ServiceError):
            services.assign(self.coord, t, self.coord, self.today)
        with self.assertRaises(services.ServiceError):
            services.assign(self.coord, t, self.tech, None)

    def test_technician_cannot_close(self):
        t = self.new_ticket()
        services.assign(self.coord, t, self.tech, self.today)
        services.record_visit(self.tech, t, "x", "y")
        with self.assertRaises(services.NotAllowed):
            services.coordinator_close(self.tech, t, "done")
        with self.assertRaises(services.NotAllowed):
            services.client_confirm(self.tech, t, True)
        self.assertEqual(t.status, S.FIXED)

    def test_other_technician_cannot_touch_ticket(self):
        t = self.new_ticket()
        services.assign(self.coord, t, self.tech, self.today)
        with self.assertRaises(services.NotAllowed):
            services.start_work(self.tech2, t)

    def test_client_cannot_confirm_before_fixed(self):
        t = self.new_ticket()
        with self.assertRaises(services.ServiceError):
            services.client_confirm(self.client_user, t, True)

    def test_coordinator_can_close_after_call(self):
        t = self.new_ticket()
        services.assign(self.coord, t, self.tech, self.today)
        services.record_visit(self.tech, t, "x", "y")
        services.coordinator_close(self.coord, t, "Client confirmed on call")
        self.assertEqual(t.status, S.CLOSED)

    def test_invalid_transitions_rejected(self):
        t = self.new_ticket()
        with self.assertRaises(services.ServiceError):
            services.coordinator_close(self.coord, t, "skip ahead")  # New -> Closed
        services.cancel(self.coord, t, "Duplicate")
        with self.assertRaises(services.ServiceError):
            services.assign(self.coord, t, self.tech, self.today)  # Cancelled is final
        self.assertEqual(TicketHistory.objects.filter(ticket=t).count(), 2)

    def test_every_transition_in_table_is_a_known_status(self):
        valid = set(S.values)
        for old, news in services.ALLOWED_TRANSITIONS.items():
            self.assertIn(old, valid)
            self.assertTrue(news <= valid)

    def test_overdue(self):
        t = self.new_ticket(priority="Urgent")
        Ticket.objects.filter(pk=t.pk).update(due_date=self.today - timedelta(days=1))
        t.refresh_from_db()
        self.assertTrue(t.is_overdue)
        Ticket.objects.filter(pk=t.pk).update(status=S.FIXED)
        t.refresh_from_db()
        self.assertFalse(t.is_overdue)


class ApiTests(Base):
    def login(self, user):
        api = APIClient()
        r = api.post("/api/auth/login/", {"email": user.email, "password": "pass1234"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        api.credentials(HTTP_AUTHORIZATION="Token " + r.json()["token"])
        return api

    def test_role_scoped_lists(self):
        mine = self.new_ticket()
        others = self.new_ticket(user=self.coord, system=self.other_system)
        services.assign(self.coord, others, self.tech2, self.today)

        ids = lambda r: {t["id"] for t in r.json()}
        self.assertEqual(ids(self.login(self.client_user).get("/api/tickets/")), {mine.id})
        self.assertEqual(ids(self.login(self.tech).get("/api/tickets/")), set())
        self.assertEqual(ids(self.login(self.tech2).get("/api/tickets/")), {others.id})
        self.assertEqual(ids(self.login(self.manager).get("/api/tickets/")), {mine.id, others.id})
        self.assertEqual(self.login(self.client_user).get(f"/api/tickets/{others.id}/").status_code, 404)

    def test_client_create_and_confirm_over_api(self):
        api = self.login(self.client_user)
        r = api.post("/api/tickets/", {"system": self.system.id, "problem": "No sound", "priority": "Urgent"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        tid = r.json()["ticket"]["id"]
        self.assertEqual(r.json()["ticket"]["coverage"], "Paid")

        coord = self.login(self.coord)
        r = coord.post(f"/api/tickets/{tid}/assign/", {"technician": self.tech.id, "visit_date": str(self.today)}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        tech = self.login(self.tech)
        r = tech.post(f"/api/tickets/{tid}/visit/", {"problem_found": "a", "work_done": "b"}, format="json")
        self.assertEqual(r.json()["status"], "Fixed")
        r = tech.post(f"/api/tickets/{tid}/close/", {"reason": "done"}, format="json")
        self.assertEqual(r.status_code, 403)
        r = api.post(f"/api/tickets/{tid}/confirm/", {"working": True}, format="json")
        self.assertEqual(r.json()["status"], "Closed")

    def test_manager_is_read_only(self):
        t = self.new_ticket()
        api = self.login(self.manager)
        r = api.post(f"/api/tickets/{t.id}/assign/", {"technician": self.tech.id, "visit_date": str(self.today)}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(api.get("/api/dashboard/").status_code, 200)

    def test_bad_login(self):
        r = APIClient().post("/api/auth/login/", {"email": "c@x.com", "password": "wrong"}, format="json")
        self.assertEqual(r.status_code, 400)


class SignupTests(TestCase):
    def payload(self, **over):
        data = {"name": "Priya Nair", "email": "Priya@Example.com", "phone": "+91 98765 43210",
                "address": "4 Lake Road, Pune", "password": "Sunset-Villa-42"}
        data.update(over)
        return data

    def test_signup_creates_client_and_logs_in(self):
        api = APIClient()
        r = api.post("/api/auth/signup/", self.payload(), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["user"]["role"], "client")
        user = User.objects.get(email="priya@example.com")
        self.assertEqual(user.client_profile.phone, "+91 98765 43210")

        api.credentials(HTTP_AUTHORIZATION="Token " + r.json()["token"])
        r = api.post("/api/systems/", {"type": "audio", "brand": "Bose", "installed_date": "2026-01-10"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        r = api.post("/api/tickets/", {"system": r.json()["id"], "problem": "No sound in den", "priority": "Normal"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["ticket"]["coverage"], "Paid")  # no contract recorded by staff yet

    def test_signup_cannot_take_over_existing_client(self):
        Client.objects.create(name="Existing", email="priya@example.com")
        r = APIClient().post("/api/auth/signup/", self.payload(), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.json()["errors"])
        self.assertFalse(User.objects.filter(email="priya@example.com").exists())

    def test_signup_rejects_duplicate_user_and_weak_password(self):
        User.objects.create_user("priya@example.com", "x" * 10, name="P", role="coordinator")
        r = APIClient().post("/api/auth/signup/", self.payload(password="12345678"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()["errors"]), {"email", "password"})

    def test_signup_always_makes_a_client(self):
        r = APIClient().post("/api/auth/signup/", self.payload(role="manager"), format="json")
        self.assertEqual(r.json()["user"]["role"], "client")

    def test_staff_cannot_use_client_add_system(self):
        coord = User.objects.create_user("c@x.com", "pass1234", name="C", role="coordinator")
        with self.assertRaises(services.NotAllowed):
            services.add_own_system(coord, "audio", "", date(2026, 1, 1))

    def test_future_install_date_rejected(self):
        api = APIClient()
        r = api.post("/api/auth/signup/", self.payload(), format="json")
        api.credentials(HTTP_AUTHORIZATION="Token " + r.json()["token"])
        future = timezone.localdate() + timedelta(days=3)
        r = api.post("/api/systems/", {"type": "audio", "installed_date": str(future)}, format="json")
        self.assertEqual(r.status_code, 400)


class ClientRecordTests(Base):
    def login(self, user):
        api = APIClient()
        r = api.post("/api/auth/login/", {"email": user.email, "password": "pass1234"}, format="json")
        api.credentials(HTTP_AUTHORIZATION="Token " + r.json()["token"])
        return api

    def test_default_end_is_12_months(self):
        self.assertEqual(services.default_contract_end(date(2026, 3, 1)), date(2027, 2, 28))
        self.assertEqual(services.default_contract_end(date(2024, 2, 29)), date(2025, 2, 27))

    def test_coordinator_adds_warranty_and_new_tickets_use_it(self):
        api = self.login(self.coord)
        r = api.post(f"/api/clients/{self.client_rec.id}/contracts/",
                     {"type": "Warranty", "start_date": str(self.today - timedelta(days=30))}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["coverage_today"], "Warranty")
        self.assertEqual(self.new_ticket().coverage, "Warranty")

    def test_adding_contract_does_not_change_existing_tickets(self):
        old = self.new_ticket()
        services.add_contract(self.coord, self.client_rec, "AMC", self.today)
        old.refresh_from_db()
        self.assertEqual(old.coverage, "Paid")

    def test_overlap_and_bad_dates_rejected(self):
        services.add_contract(self.coord, self.client_rec, "AMC", self.today)
        with self.assertRaises(services.ServiceError):
            services.add_contract(self.coord, self.client_rec, "AMC", self.today + timedelta(days=100))
        with self.assertRaises(services.ServiceError):
            services.add_contract(self.coord, self.client_rec, "Warranty", self.today, self.today - timedelta(days=1))
        # A Warranty may overlap an AMC (different type).
        services.add_contract(self.coord, self.client_rec, "Warranty", self.today)

    def test_only_coordinator_manages_contracts(self):
        for u in (self.client_user, self.tech, self.manager):
            with self.assertRaises(services.NotAllowed):
                services.add_contract(u, self.client_rec, "AMC", self.today)
        r = self.login(self.manager).post(f"/api/clients/{self.client_rec.id}/contracts/",
                                          {"type": "AMC", "start_date": str(self.today)}, format="json")
        self.assertEqual(r.status_code, 403)
        r = self.login(self.client_user).get(f"/api/clients/{self.client_rec.id}/")
        self.assertEqual(r.status_code, 403)

    def test_remove_contract(self):
        c = services.add_contract(self.coord, self.client_rec, "AMC", self.today)
        r = self.login(self.coord).delete(f"/api/contracts/{c.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["coverage_today"], "Paid")

    def test_coordinator_adds_system_for_client(self):
        r = self.login(self.coord).post(f"/api/clients/{self.other.id}/systems/",
                                        {"type": "curtains", "brand": "Somfy", "installed_date": str(self.today)}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(r.json()["systems"]), 2)

    def test_client_cannot_add_system_to_other_client(self):
        with self.assertRaises(services.NotAllowed):
            services.add_system(self.client_user, "audio", "", self.today, client=self.other)


class DemoTests(TestCase):
    def test_seed_and_demo_logins(self):
        from django.core.management import call_command
        from io import StringIO
        call_command("seed_demo", "--reset", stdout=StringIO())
        self.assertEqual(Ticket.objects.count(), 8)
        self.assertEqual(Ticket.objects.order_by("id").first().ticket_no, "SC-0001")
        r = APIClient().get("/api/auth/demo/")
        emails = [a["email"] for a in r.json()["accounts"]]
        self.assertEqual(len(emails), 8)
        for email in emails:
            r = APIClient().post("/api/auth/login/", {"email": email, "password": "demo1234"}, format="json")
            self.assertEqual(r.status_code, 200, email)
        self.assertTrue(User.objects.get(email="admin@demo.com").is_superuser)

    def test_demo_list_hidden_when_off(self):
        with self.settings(DEMO_MODE=False):
            self.assertEqual(APIClient().get("/api/auth/demo/").json()["accounts"], [])


class HardeningTests(Base):
    def test_login_works_with_a_stale_token(self):
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")
        r = api.post("/api/auth/login/", {"email": "coord@x.com", "password": "pass1234"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(api.get("/api/auth/demo/").status_code, 200)

    def test_email_is_stored_lowercase_and_login_ignores_case(self):
        u = User(email="Mixed.Case@Example.COM", name="M", role="coordinator")
        u.set_password("pass1234")
        u.save()  # e.g. a user added in /admin/
        self.assertEqual(User.objects.get(pk=u.pk).email, "mixed.case@example.com")
        r = APIClient().post("/api/auth/login/", {"email": "MIXED.case@example.com", "password": "pass1234"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_bad_ids_and_types_give_400_not_500(self):
        api = APIClient()
        r = api.post("/api/auth/login/", {"email": "c@x.com", "password": "pass1234"}, format="json")
        api.credentials(HTTP_AUTHORIZATION="Token " + r.json()["token"])
        self.assertEqual(api.post("/api/tickets/", {"system": "abc", "problem": "x"}, format="json").status_code, 400)
        self.assertEqual(api.post("/api/tickets/check/", {"system": [1]}, format="json").status_code, 400)
        r = api.post("/api/tickets/", {"system": self.system.id, "problem": 123}, format="json")
        self.assertEqual(r.status_code, 400)
        r = api.post("/api/tickets/", {"system": self.system.id, "problem": "Lights off", "priority": ["Urgent"]}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_problem_length_limit(self):
        with self.assertRaises(services.ServiceError):
            services.create_ticket(self.client_user, self.system, "x" * (services.PROBLEM_MAX_LENGTH + 1))

    def test_stale_ticket_is_not_overwritten(self):
        t = self.new_ticket()
        services.assign(self.coord, t, self.tech, self.today)
        services.record_visit(self.tech, t, "a", "b")
        stale = Ticket.objects.get(pk=t.pk)          # coordinator's page loaded: Fixed
        services.client_confirm(self.client_user, t, working=False)  # client says still broken
        with self.assertRaises(services.ServiceError):
            services.coordinator_close(self.coord, stale, "Confirmed on call")
        self.assertEqual(Ticket.objects.get(pk=t.pk).status, S.REOPENED)
