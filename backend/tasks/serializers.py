"""
Serializers for task API.
"""
from rest_framework import serializers


class TaskSerializer(serializers.Serializer):
    """Serializer for task input/output."""
    id = serializers.CharField(required=False, allow_null=True)
    title = serializers.CharField(required=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    estimated_hours = serializers.FloatField(required=False, default=0, min_value=0)
    importance = serializers.IntegerField(required=False, default=5, min_value=1, max_value=10)
    dependencies = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
        allow_empty=True
    )


class TaskAnalysisSerializer(serializers.Serializer):
    """Serializer for task analysis request."""
    tasks = TaskSerializer(many=True, required=True)
    strategy = serializers.ChoiceField(
        choices=['smart_balance', 'fastest_wins', 'high_impact', 'deadline_driven'],
        required=False,
        default='smart_balance'
    )
    weights = serializers.DictField(
        child=serializers.FloatField(),
        required=False,
        allow_null=True
    )


