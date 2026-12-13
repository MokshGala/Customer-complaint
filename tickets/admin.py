from django.contrib import admin

from .models import Client, Contract, System, Ticket, TicketHistory, Visit


class SystemInline(admin.TabularInline):
    model = System
    extra = 0


class ContractInline(admin.TabularInline):
    model = Contract
    extra = 0


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "phone"]
    search_fields = ["name", "email", "phone"]
    inlines = [SystemInline, ContractInline]


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    # Status changes must go through services.py, so it is read-only here.
    list_display = ["ticket_no", "client", "system", "priority", "coverage", "status", "assigned_to", "due_date"]
    list_filter = ["status", "coverage", "priority"]
    readonly_fields = [f.name for f in Ticket._meta.fields]


admin.site.register([Visit, TicketHistory])
