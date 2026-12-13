"""Seed demo data: 1 admin, 1 manager, 1 coordinator, 2 technicians, 3 clients
with systems and contracts, and 8 tickets spread across the statuses.

    python manage.py seed_demo          # refuses if there is already data
    python manage.py seed_demo --reset  # WIPES THE WHOLE DATABASE, then seeds

The logins are listed in accounts/demo.py (password: demo1234).
"""
from datetime import timedelta

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.demo import DEMO_ACCOUNTS, DEMO_PASSWORD
from accounts.models import User
from tickets import services
from tickets.models import Client, Contract, System, Ticket

PASSWORD = DEMO_PASSWORD


class Command(BaseCommand):
    help = "Create demo users, clients and tickets, and print the logins."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true",
                            help="Delete ALL data first (also restarts ticket numbers at SC-0001).")

    def handle(self, *args, reset=False, **opts):
        if reset:
            # flush empties every table and restarts the id counters.
            call_command("flush", interactive=False, verbosity=0)
        elif User.objects.exists() or Client.objects.exists():
            raise CommandError("There is already data. Run `python manage.py seed_demo --reset` to replace it.")
        with transaction.atomic():
            self.seed()

    def seed(self):
        accounts = {email: (name, role) for email, name, role, _ in DEMO_ACCOUNTS}

        def user(email):
            name, role = accounts[email]
            if role == "admin":
                # Superuser: opens /admin/; in the app it has the Manager view.
                return User.objects.create_superuser(email, PASSWORD, name=name)
            return User.objects.create_user(email, PASSWORD, name=name, role=role)

        today = timezone.localdate()
        d = lambda days: today + timedelta(days=days)

        user("admin@demo.com")
        user("manager@demo.com")
        coord = user("coordinator@demo.com")
        tech1 = user("tech1@demo.com")
        tech2 = user("tech2@demo.com")

        def client(email, name, phone, address):
            return Client.objects.create(name=name, email=email, phone=phone, address=address, user=user(email))

        # Client 1: installed 4 months ago -> in Warranty.
        kapoor = client("kapoor@demo.com", "Anil Kapoor", "+91 98200 11111", "12 Sea View, Worli, Mumbai")
        k_light = System.objects.create(client=kapoor, type="lighting", brand="Lutron", installed_date=d(-120))
        k_theatre = System.objects.create(client=kapoor, type="home_theatre", brand="Sony / Denon", installed_date=d(-120))
        Contract.objects.create(client=kapoor, type="Warranty", start_date=d(-120), end_date=d(-120 + 365))

        # Client 2: warranty over, AMC renewed -> AMC.
        iyer = client("iyer@demo.com", "Lakshmi Iyer", "+91 98200 22222", "Villa 7, Palm Grove, Bandra")
        i_audio = System.objects.create(client=iyer, type="audio", brand="Sonos", installed_date=d(-500))
        i_curtains = System.objects.create(client=iyer, type="curtains", brand="Somfy", installed_date=d(-500))
        Contract.objects.create(client=iyer, type="Warranty", start_date=d(-500), end_date=d(-135))
        Contract.objects.create(client=iyer, type="AMC", start_date=d(-134), end_date=d(231))

        # Client 3: warranty and AMC both expired -> Paid.
        dsouza = client("dsouza@demo.com", "Neil D'Souza", "+91 98200 33333", "Flat 1801, Hill Crest, Powai")
        d_light = System.objects.create(client=dsouza, type="lighting", brand="Crestron", installed_date=d(-900))
        Contract.objects.create(client=dsouza, type="Warranty", start_date=d(-900), end_date=d(-535))
        Contract.objects.create(client=dsouza, type="AMC", start_date=d(-534), end_date=d(-170))

        def backdate(t, days_ago):
            """Pretend a ticket was reported `days_ago` days back."""
            created = timezone.now() - timedelta(days=days_ago)
            t.created_at = created
            t.due_date = services.due_date_for(t.priority, timezone.localdate(created))
            t.save()
            t.history.update(changed_at=created)

        def new(u, system, problem, prio, days_ago=0):
            t, _ = services.create_ticket(u, system, problem, prio)
            if days_ago:
                backdate(t, days_ago)
            return t

        # 1. New, just reported by client (Warranty).
        new(kapoor.user, k_theatre, "Projector turns on but there is no picture, just a blue screen.", "Normal")

        # 2. New, logged by coordinator for a client who phoned (Paid).
        new(coord, d_light, "Client called: bedroom scene keypad not responding since yesterday.", "Low")

        # 3. Assigned, visit tomorrow (AMC).
        t3 = new(iyer.user, i_curtains, "Living room curtain motor stops halfway.", "Normal")
        services.assign(coord, t3, tech2, d(1))

        # 4. In Progress and OVERDUE: urgent from 2 days ago.
        t4 = new(kapoor.user, k_light, "Whole ground floor lighting is dead. Main panel shows an error.", "Urgent", days_ago=2)
        services.assign(coord, t4, tech1, today)
        services.start_work(tech1, t4)

        # 5. Fixed, waiting for the client to confirm (AMC).
        t5 = new(iyer.user, i_audio, "Kitchen speaker keeps dropping off the network.", "Normal", days_ago=1)
        services.assign(coord, t5, tech1, today)
        services.record_visit(tech1, t5, "Speaker on a weak Wi-Fi band", "Moved to wired bridge, re-grouped all rooms")

        # 6. Closed: confirmed by the client 10 days ago.
        t6 = new(dsouza.user, d_light, "Dimmer in study buzzes loudly.", "Low", days_ago=14)
        services.assign(coord, t6, tech2, today)
        services.record_visit(tech2, t6, "Incompatible LED driver", "Replaced the driver with a dimmable one")
        services.client_confirm(dsouza.user, t6, working=True)
        Ticket.objects.filter(pk=t6.pk).update(closed_at=timezone.now() - timedelta(days=10))

        # 7. REPEAT: same system again within 30 days; client said the first fix did not work -> Reopened.
        t7 = new(dsouza.user, d_light, "Study dimmer is buzzing again.", "Normal", days_ago=1)
        services.assign(coord, t7, tech2, today)
        services.record_visit(tech2, t7, "Driver loose", "Re-seated driver")
        services.client_confirm(dsouza.user, t7, working=False)

        # 8. On Hold: client not home, technician noted it.
        t8 = new(kapoor.user, k_light, "Pathway garden lights do not switch on at sunset.", "Low", days_ago=3)
        services.assign(coord, t8, tech1, today)
        services.put_on_hold(tech1, t8, "Client not home, called twice, no answer")

        self.stdout.write(self.style.SUCCESS(f"\nDemo data ready: {Ticket.objects.count()} tickets.\n"))
        self.stdout.write(f"Password for every demo login: {PASSWORD}\n")
        for email, _, role, _ in DEMO_ACCOUNTS:
            self.stdout.write(f"  {role.capitalize():<12} {email}")
        self.stdout.write("")
