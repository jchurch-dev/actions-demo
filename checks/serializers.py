from rest_framework import serializers

from .models import Check, Service


class ServiceSerializer(serializers.ModelSerializer):
    availability = serializers.FloatField(read_only=True, allow_null=True)
    last_status = serializers.CharField(read_only=True)

    class Meta:
        model = Service
        fields = ["id", "name", "url", "availability", "last_status", "created_at"]


class CheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = Check
        fields = ["id", "ok", "latency_ms", "checked_at"]
