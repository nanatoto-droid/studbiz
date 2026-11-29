
from django.db import models
from business.models import Business


class PartnershipRequest(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Accepted", "Accepted"),
        ("Declined", "Declined"),
    ]

    sender = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="sent_requests")
    receiver = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="received_requests")
    message = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender.name} -> {self.receiver.name} [{self.status}]"

class Feedback(models.Model):
    """Stores feedback from the contact form so admins can review it."""
    name = models.CharField(max_length=150)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)

    def __str__(self):
        return f"Feedback from {self.name} - {self.created_at.strftime('%Y-%m-%d')}"    