from rest_framework import serializers

from .models import WorkflowAction, WorkflowTask


class TaskSerializer(serializers.ModelSerializer):
    stage_label = serializers.CharField(source="stage.label", read_only=True)
    stage_key = serializers.CharField(source="stage.key", read_only=True)
    doc_type = serializers.CharField(source="instance.definition.doc_type", read_only=True)
    allowed_actions = serializers.JSONField(source="stage.allowed_actions", read_only=True)
    subject = serializers.SerializerMethodField()
    subject_id = serializers.SerializerMethodField()
    subject_employee = serializers.SerializerMethodField()
    assignee_name = serializers.CharField(source="assignee.get_full_name", read_only=True)
    on_behalf_of_name = serializers.CharField(
        source="on_behalf_of.get_full_name", read_only=True)

    class Meta:
        model = WorkflowTask
        fields = [
            "id", "instance", "stage_key", "stage_label", "doc_type", "allowed_actions",
            "subject", "subject_id", "subject_employee",
            "assignee", "assignee_name", "on_behalf_of", "on_behalf_of_name",
            "status", "due_at", "created_at", "acted_at", "escalated_at",
        ]

    def get_subject(self, obj):
        s = obj.instance.subject
        return str(s) if s else None

    def get_subject_id(self, obj):
        return obj.instance.subject_id

    def get_subject_employee(self, obj):
        s = obj.instance.subject
        emp = getattr(s, "employee", None)
        if emp:
            return {"name": emp.full_name, "p_no": emp.p_no}
        return None


class ActionSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.get_full_name", read_only=True)

    class Meta:
        model = WorkflowAction
        fields = "__all__"


class ActSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=["APPROVE", "VERIFY", "SCORE", "COMMENT", "RETURN", "FORWARD", "REJECT"]
    )
    comment = serializers.CharField(required=False, allow_blank=True)
    payload = serializers.JSONField(required=False)
