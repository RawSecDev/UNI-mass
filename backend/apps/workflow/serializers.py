from rest_framework import serializers

from .models import WorkflowAction, WorkflowTask


class TaskSerializer(serializers.ModelSerializer):
    stage_label = serializers.CharField(source="stage.label", read_only=True)
    stage_key = serializers.CharField(source="stage.key", read_only=True)
    doc_type = serializers.CharField(source="instance.definition.doc_type", read_only=True)
    subject = serializers.SerializerMethodField()
    assignee_name = serializers.CharField(source="assignee.get_full_name", read_only=True)

    class Meta:
        model = WorkflowTask
        fields = [
            "id", "instance", "stage_key", "stage_label", "doc_type", "subject",
            "assignee", "assignee_name", "status", "due_at", "created_at", "acted_at",
        ]

    def get_subject(self, obj):
        s = obj.instance.subject
        return str(s) if s else None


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
