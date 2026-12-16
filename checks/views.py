from django.db import DatabaseError, connection
from django.http import JsonResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Service
from .serializers import CheckSerializer, ServiceSerializer


def healthz(request):
    """Liveness: the process is up and can answer a request."""
    return JsonResponse({"status": "ok"})


def readyz(request):
    """Readiness: the service can reach its database."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ready"})


class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer

    @action(detail=True, methods=["get", "post"])
    def checks(self, request, pk=None):
        service = self.get_object()
        if request.method == "POST":
            serializer = CheckSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(service=service)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(CheckSerializer(service.recent_checks(), many=True).data)
