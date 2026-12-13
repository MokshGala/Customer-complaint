from django.conf import settings
from django.db import models
from django.utils import timezone


class Client(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    # The login account for this client (a User with role=client), if any.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="client_profile",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class System(models.Model):
    class Type(models.TextChoices):
        LIGHTING = "lighting", "Lighting"
        HOME_THEATRE = "home_theatre", "Home theatre"
        AUDIO = "audio", "Audio"
        CURTAINS = "curtains", "Motorised curtains"

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="systems")
    type = models.CharField(max_length=20, choices=Type.choices)
    brand = models.CharField(max_length=100, blank=True)
    installed_date = models.DateField()

    def __str__(self):
        return f"{self.get_type_display()} – {self.brand}".strip(" –")


class Contract(models.Model):
    class Type(models.TextChoices):
        WARRANTY = "Warranty", "Warranty"
        AMC = "AMC", "AMC"

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="contracts")
    type = models.CharField(max_length=10, choices=Type.choices)
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        ordering = ["-end_date"]

    def is_active_on(self, day):
        return self.start_date <= day <= self.end_date

    def __str__(self):
        return f"{self.type} {self.start_date} → {self.end_date}"


class Ticket(models.Model):
    class Priority(models.TextChoices):
        URGENT = "Urgent", "Urgent"
        NORMAL = "Normal", "Normal"
        LOW = "Low", "Low"

    class Coverage(models.TextChoices):
        WARRANTY = "Warranty", "Warranty"
        AMC = "AMC", "AMC"
        PAID = "Paid", "Paid"

    class Status(models.TextChoices):
        NEW = "New", "New"
        ASSIGNED = "Assigned", "Assigned"
        IN_PROGRESS = "In Progress", "In Progress"
        FIXED = "Fixed", "Fixed"
        CLOSED = "Closed", "Closed"
        ON_HOLD = "On Hold", "On Hold"
        REOPENED = "Reopened", "Reopened"
        CANCELLED = "Cancelled", "Cancelled"

    # Statuses in which a ticket can no longer be overdue.
    NOT_OVERDUE_STATUSES = (Status.FIXED, Status.CLOSED, Status.CANCELLED)
    OPEN_STATUSES = (
        Status.NEW, Status.ASSIGNED, Status.IN_PROGRESS,
        Status.FIXED, Status.ON_HOLD, Status.REOPENED,
    )

    ticket_no = models.CharField(max_length=20, unique=True, editable=False)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="tickets")
    system = models.ForeignKey(System, on_delete=models.PROTECT, related_name="tickets")
    problem = models.TextField()
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.NORMAL)
    # Decided once, on the day the complaint is reported. Never recomputed.
    coverage = models.CharField(max_length=10, choices=Coverage.choices, editable=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reported_tickets",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="assigned_tickets",
    )
    visit_date = models.DateField(null=True, blank=True)
    due_date = models.DateField()
    is_repeat = models.BooleanField(default=False)
    client_confirmed = models.BooleanField(default=False)
    closed_at = models.DateTimeField(null=True, blank=True)
    close_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.ticket_no

    @property
    def is_overdue(self):
        return (
            self.status not in self.NOT_OVERDUE_STATUSES
            and self.due_date < timezone.localdate()
        )


class Visit(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="visits")
    technician = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="visits")
    visit_date = models.DateField()
    problem_found = models.TextField()
    work_done = models.TextField()

    class Meta:
        ordering = ["-visit_date", "-id"]


class TicketHistory(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="history")
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20)
    note = models.CharField(max_length=255, blank=True)
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["changed_at", "id"]
        verbose_name_plural = "ticket history"
