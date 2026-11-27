# business/management/commands/load_demo_data.py
import io
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from business.models import Business, Product, Sale, Expense
from network.models import PartnershipRequest

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


def _make_logo(text, color_a, color_b, size=(600, 400)):
    """Return a ContentFile with a gradient card and the initials."""
    if not PIL_AVAILABLE:
        return None
    img = Image.new("RGB", size, color_a)
    draw = ImageDraw.Draw(img)
    for y in range(size[1]):
        ratio = y / size[1]
        r = int(int(color_a[1:3], 16) * (1 - ratio) + int(color_b[1:3], 16) * ratio)
        g = int(int(color_a[3:5], 16) * (1 - ratio) + int(color_b[3:5], 16) * ratio)
        b = int(int(color_a[5:7], 16) * (1 - ratio) + int(color_b[5:7], 16) * ratio)
        draw.line([(0, y), (size[0], y)], fill=(r, g, b))

    initials = "".join(part[0] for part in text.split() if part)[:2].upper()
    try:
        font = ImageFont.truetype("arial.ttf", 160)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), initials, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size[0] - tw) // 2 - bbox[0]
    y = (size[1] - th) // 2 - bbox[1]
    draw.text((x, y), initials, font=font, fill=(255, 255, 255))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80, optimize=True)
    buf.seek(0)
    return ContentFile(buf.read(), name=f"{initials.lower()}.jpg")


class Command(BaseCommand):
    help = "Load the complete demo dataset."

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()

        User.objects.filter(username__in=["amina", "brian", "faith", "kevin"]).delete()

        amina = User.objects.create_user(username="amina", password="pass12345", first_name="Amina", last_name="Otieno")
        brian = User.objects.create_user(username="brian", password="pass12345", first_name="Brian", last_name="Kiptoo")
        faith = User.objects.create_user(username="faith", password="pass12345", first_name="Faith", last_name="Wanjiru")
        kevin = User.objects.create_user(username="kevin", password="pass12345", first_name="Kevin", last_name="Mwangi")

        biz_a = Business.objects.create(owner=amina, name="Amina's Kitchen", category="Food",
            university="Strathmore Institute", phone="0711000001",
            description="Home-cooked chapatis, samosas and fresh juice for students.",
            is_approved=True)
        biz_b = Business.objects.create(owner=brian, name="Brian's Tech Repairs", category="Technology",
            university="Strathmore Institute", phone="0722000002",
            description="Laptop and phone repairs for students.",
            is_approved=True)
        biz_f = Business.objects.create(owner=faith, name="Faith's Thrift Finds", category="Fashion",
            university="University of Nairobi", phone="0733000003",
            description="Affordable second-hand fashion and accessories.",
            is_approved=False)
        biz_k = Business.objects.create(owner=kevin, name="Kevin's Barber Studio", category="Beauty",
            university="Strathmore Institute", phone="0744000004",
            description="On-campus barber services.",
            is_approved=True)

        for biz, c1, c2 in [
            (biz_a, "#d6f2e3", "#d6e7ff"),
            (biz_b, "#eaf3ff", "#b8f2d0"),
            (biz_f, "#ffe0e6", "#d6e7ff"),
            (biz_k, "#eafaf1", "#fde2c6"),
        ]:
            logo = _make_logo(biz.name, c1, c2)
            if logo:
                biz.image.save(logo.name, logo, save=True)
                biz.image_uploaded_at = timezone.now()
                biz.save(update_fields=["image_uploaded_at"])

        p_chapati = Product.objects.create(business=biz_a, name="Chapati", selling_price=Decimal("20.00"), stock=100, reorder_level=20)
        p_samosa  = Product.objects.create(business=biz_a, name="Samosa", selling_price=Decimal("30.00"), stock=60, reorder_level=10)
        p_juice   = Product.objects.create(business=biz_a, name="Juice 300ml", selling_price=Decimal("50.00"), stock=15, reorder_level=15)
        p_screen  = Product.objects.create(business=biz_b, name="Screen Replacement", selling_price=Decimal("1500.00"), stock=5, reorder_level=1)
        p_battery = Product.objects.create(business=biz_b, name="Battery Replacement", selling_price=Decimal("800.00"), stock=8, reorder_level=2)
        p_denim   = Product.objects.create(business=biz_f, name="Denim Jacket", selling_price=Decimal("1200.00"), stock=3, reorder_level=1)
        p_cut     = Product.objects.create(business=biz_k, name="Haircut", selling_price=Decimal("300.00"), stock=40, reorder_level=5)

        def make_sale(business, product, qty, method, when):
            total = product.selling_price * qty
            Sale.objects.create(business=business, product=product, quantity=qty,
                unit_price=product.selling_price, total_amount=total,
                payment_method=method, date=when)
            product.stock -= qty
            product.save(update_fields=["stock"])

        make_sale(biz_a, p_chapati, 10, "Cash",   today)
        make_sale(biz_a, p_samosa,   5, "M-PESA", today - timedelta(days=3))
        make_sale(biz_a, p_juice,    2, "Cash",   today.replace(day=1))
        make_sale(biz_a, p_chapati, 20, "Cash",   today - timedelta(days=40))
        make_sale(biz_b, p_screen,   1, "M-PESA", today - timedelta(days=1))
        make_sale(biz_b, p_battery,  2, "Cash",   today)
        make_sale(biz_k, p_cut,      3, "M-PESA", today)

        Expense.objects.create(business=biz_a, description="Cooking gas refill", category="Supplies", amount=Decimal("300.00"), date=today)
        Expense.objects.create(business=biz_a, description="Boda transport to market", category="Logistics", amount=Decimal("120.00"), date=today - timedelta(days=3))
        Expense.objects.create(business=biz_a, description="Old packaging stock", category="Supplies", amount=Decimal("80.00"), date=today - timedelta(days=40))
        Expense.objects.create(business=biz_b, description="Spare parts order", category="Inventory", amount=Decimal("1200.00"), date=today - timedelta(days=6))
        Expense.objects.create(business=biz_k, description="Clippers maintenance", category="Equipment", amount=Decimal("200.00"), date=today - timedelta(days=4))

        PartnershipRequest.objects.create(sender=biz_a, receiver=biz_b,
            message="Hi Brian, I'd like to partner for snack deliveries.", status="Accepted")
        PartnershipRequest.objects.create(sender=biz_a, receiver=biz_k,
            message="Hi Kevin, want to partner for student discounts?", status="Pending")
        PartnershipRequest.objects.create(sender=biz_b, receiver=biz_k,
            message="Hi Kevin, can we partner for bundles?", status="Declined")

        self.stdout.write(self.style.SUCCESS("Demo data loaded."))
        self.stdout.write("Logins (password: pass12345): amina, brian, faith, kevin")