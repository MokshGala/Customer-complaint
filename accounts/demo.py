"""The demo logins, in one place: created by `seed_demo` and listed in the README.
They are not shown in the app."""

DEMO_PASSWORD = "demo1234"

# (email, name, role, what to try with it)
DEMO_STAFF = [
    ("admin@demo.com", "Demo Admin", "admin", "Back office at /admin/ (staff, clients, contracts). In the app: dashboard."),
    ("manager@demo.com", "Meera Shah", "manager", "Read-only dashboard: status, overdue, repeat, per technician."),
    ("coordinator@demo.com", "Rohan Mehta", "coordinator", "Inbox, assign technicians, log calls, clients & warranties."),
    ("tech1@demo.com", "Arjun Patel", "technician", "Has an overdue urgent job and an on-hold job."),
    ("tech2@demo.com", "Sana Khan", "technician", "Has a curtain visit booked for tomorrow."),
]
DEMO_CLIENTS = [
    ("kapoor@demo.com", "Anil Kapoor", "client", "In Warranty. Has an overdue urgent ticket and a new one."),
    ("iyer@demo.com", "Lakshmi Iyer", "client", "On AMC. A ticket is Fixed: answer “Is it working now?”"),
    ("dsouza@demo.com", "Neil D'Souza", "client", "No active cover (Paid). Has a Repeat ticket."),
]
DEMO_ACCOUNTS = DEMO_STAFF + DEMO_CLIENTS
