
from .models import PartnershipRequest


def can_see_phone(viewer_business, target_business):
    """True if accepted partnership exists in either direction."""
    if viewer_business is None or target_business is None:
        return False
    if viewer_business.id == target_business.id:
        return True
    return PartnershipRequest.objects.filter(
        status="Accepted"
    ).filter(
        sender=viewer_business, receiver=target_business
    ).exists() or PartnershipRequest.objects.filter(
        status="Accepted"
    ).filter(
        sender=target_business, receiver=viewer_business
    ).exists()