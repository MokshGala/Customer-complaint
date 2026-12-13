from rest_framework import serializers

from .models import Client, Contract, System, Ticket, TicketHistory, Visit


class SystemSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)

    class Meta:
        model = System
        fields = ["id", "client", "type", "type_label", "brand", "installed_date"]


class ContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contract
        fields = ["id", "type", "start_date", "end_date"]


class ClientSerializer(serializers.ModelSerializer):
    systems = SystemSerializer(many=True, read_only=True)
    contracts = ContractSerializer(many=True, read_only=True)

    class Meta:
        model = Client
        fields = ["id", "name", "email", "phone", "address", "systems", "contracts"]


class VisitSerializer(serializers.ModelSerializer):
    technician_name = serializers.CharField(source="technician.name", read_only=True)

    class Meta:
        model = Visit
        fields = ["id", "technician_name", "visit_date", "problem_found", "work_done"]


class HistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.name", read_only=True)

    class Meta:
        model = TicketHistory
        fields = ["id", "changed_by_name", "old_status", "new_status", "note", "changed_at"]


class TicketListSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.name", read_only=True)
    system_label = serializers.CharField(source="system.__str__", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.name", read_only=True, default=None)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id", "ticket_no", "client", "client_name", "system", "system_label", "problem",
            "priority", "coverage", "status", "assigned_to", "assigned_to_name", "visit_date",
            "due_date", "is_repeat", "is_overdue", "client_confirmed", "created_at",
        ]


class TicketDetailSerializer(TicketListSerializer):
    reported_by_name = serializers.CharField(source="reported_by.name", read_only=True)
    client_phone = serializers.CharField(source="client.phone", read_only=True)
    client_address = serializers.CharField(source="client.address", read_only=True)
    visits = VisitSerializer(many=True, read_only=True)
    history = HistorySerializer(many=True, read_only=True)

    class Meta(TicketListSerializer.Meta):
        fields = TicketListSerializer.Meta.fields + [
            "reported_by_name", "client_phone", "client_address",
            "closed_at", "close_reason", "visits", "history",
        ]
