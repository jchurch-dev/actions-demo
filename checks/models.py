from django.db import models

# Availability is measured over this many of a service's most recent checks.
AVAILABILITY_WINDOW = 100


class Service(models.Model):
    name = models.CharField(max_length=100, unique=True)
    url = models.URLField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def recent_checks(self):
        return self.checks.order_by("-checked_at", "-id")[:AVAILABILITY_WINDOW]

    def availability(self):
        """Share of recent checks that passed, as a percentage; None with no checks."""
        results = [check.ok for check in self.recent_checks()]
        if not results:
            return None
        return round(100 * sum(results) / len(results), 2)

    def last_status(self):
        latest = self.checks.order_by("-checked_at", "-id").first()
        if latest is None:
            return "unknown"
        return "up" if latest.ok else "down"


class Check(models.Model):
    service = models.ForeignKey(Service, related_name="checks", on_delete=models.CASCADE)
    ok = models.BooleanField()
    latency_ms = models.PositiveIntegerField()
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-checked_at", "-id"]

    def __str__(self):
        return f"{self.service} {'ok' if self.ok else 'fail'} {self.latency_ms}ms"
