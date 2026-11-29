# business/views.py
from datetime import datetime, timedelta
from decimal import Decimal

from django.db import models, transaction
from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Business, Product, Sale, Expense
from .forms import ProductForm, SaleForm, ExpenseForm
from network.models import PartnershipRequest, Feedback


def _own_business_or_none(request):
    return getattr(request.user, "business", None)


def _redirect_if_no_business(request):
    if _own_business_or_none(request) is None:
        if request.user.is_staff:
            return redirect("business:admin_dashboard")
        messages.info(request, "Please set up your business profile first.")
        return redirect("accounts:setup_business")
    return None


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _start_of_week():
    today = timezone.localdate()
    return today - timedelta(days=today.weekday())


def _start_of_month():
    return timezone.localdate().replace(day=1)


# ---------------------------------------------------------------------------
# Owner Views (Dashboard, Products, Sales, Expenses)
# ---------------------------------------------------------------------------

@login_required
def dashboard(request):
    redirect_response = _redirect_if_no_business(request)
    if redirect_response:
        return redirect_response

    business = request.user.business
    today = timezone.localdate()
    week_start = _start_of_week()
    month_start = _start_of_month()

    def totals(qs_sales, qs_expenses):
        s = qs_sales.aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")
        e = qs_expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        return s, e, (s - e)

    w_s, w_e, w_net = totals(
        Sale.objects.filter(business=business, date__gte=week_start, date__lte=today),
        Expense.objects.filter(business=business, date__gte=week_start, date__lte=today),
    )
    m_s, m_e, m_net = totals(
        Sale.objects.filter(business=business, date__gte=month_start, date__lte=today),
        Expense.objects.filter(business=business, date__gte=month_start, date__lte=today),
    )
    a_s, a_e, a_net = totals(
        Sale.objects.filter(business=business),
        Expense.objects.filter(business=business),
    )

    top_sellers = (
        Sale.objects.filter(business=business)
        .values("product__name")
        .annotate(qty=Sum("quantity"), revenue=Sum("total_amount"))
        .order_by("-qty")[:5]
    )

    low_stock = [
        p for p in Product.objects.filter(business=business)
        if p.stock <= p.reorder_level
    ]

    already_sent = set(
        PartnershipRequest.objects.filter(sender=business).values_list("receiver_id", flat=True)
    )
    suggested = (
        Business.objects.filter(is_approved=True)
        .exclude(id=business.id)
        .filter(models.Q(category=business.category) | models.Q(university=business.university))
        .exclude(id__in=already_sent)
        .order_by("name")[:5]
    )

    return render(request, "business/dashboard.html", {
        "business": business,
        "week_start": week_start, "month_start": month_start, "today": today,
        "week_sales": w_s, "week_expenses": w_e, "week_net": w_net,
        "month_sales": m_s, "month_expenses": m_e, "month_net": m_net,
        "all_sales": a_s, "all_expenses": a_e, "all_net": a_net,
        "top_sellers": top_sellers, "low_stock": low_stock, "suggested": suggested,
    })


@login_required
def product_list(request):
    r = _redirect_if_no_business(request)
    if r: return r
    products = Product.objects.filter(business=request.user.business).order_by("name")
    return render(request, "business/product_list.html", {"products": products})


@login_required
def product_add(request):
    r = _redirect_if_no_business(request)
    if r: return r
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.business = request.user.business
            product.save()
            messages.success(request, f"Product '{product.name}' added.")
            return redirect("business:product_list")
    else:
        form = ProductForm()
    return render(request, "business/product_form.html", {"form": form, "mode": "Add"})


@login_required
def product_edit(request, pk):
    r = _redirect_if_no_business(request)
    if r: return r
    product = get_object_or_404(Product, pk=pk, business=request.user.business)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect("business:product_list")
    else:
        form = ProductForm(instance=product)
    return render(request, "business/product_form.html", {"form": form, "mode": "Edit"})


@login_required
def product_delete(request, pk):
    r = _redirect_if_no_business(request)
    if r: return r
    product = get_object_or_404(Product, pk=pk, business=request.user.business)

    if product.has_sales():
        messages.error(request, "Cannot delete this product because it has sale records. Delete those sales first.")
        return redirect("business:product_list")

    if request.method == "POST":
        product.delete()
        messages.success(request, "Product deleted.")
        return redirect("business:product_list")

    return render(request, "business/product_confirm_delete.html", {"product": product})


@login_required
def sale_list(request):
    r = _redirect_if_no_business(request)
    if r: return r
    business = request.user.business
    start = _parse_date(request.GET.get("start"))
    end = _parse_date(request.GET.get("end"))
    qs = Sale.objects.filter(business=business).select_related("product").order_by("-date", "-id")
    if start: qs = qs.filter(date__gte=start)
    if end: qs = qs.filter(date__lte=end)
    total = qs.aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")
    return render(request, "business/sale_list.html", {
        "sales": qs, "total": total,
        "start": request.GET.get("start", ""), "end": request.GET.get("end", ""),
    })


@login_required
def sale_add(request):
    r = _redirect_if_no_business(request)
    if r: return r
    business = request.user.business

    if request.method == "POST":
        form = SaleForm(request.POST, business=business)
        if form.is_valid():
            product_id = form.cleaned_data["product"].id
            qty = form.cleaned_data["quantity"]
            try:
                with transaction.atomic():
                    product = Product.objects.select_for_update().get(pk=product_id, business=business)
                    if qty > product.stock:
                        raise ValueError(f"Not enough stock. Available: {product.stock}.")
                    Sale.objects.create(
                        business=business, product=product, quantity=qty,
                        unit_price=product.selling_price,
                        total_amount=product.selling_price * qty,
                        payment_method=form.cleaned_data["payment_method"],
                        date=form.cleaned_data["date"],
                    )
                    product.stock -= qty
                    product.save(update_fields=["stock"])
            except ValueError as e:
                messages.error(request, str(e))
                return render(request, "business/sale_form.html", {"form": form})
            messages.success(request, "Sale recorded and stock updated.")
            return redirect("business:sale_list")
    else:
        form = SaleForm(business=business)
    return render(request, "business/sale_form.html", {"form": form})


@login_required
def sale_delete(request, pk):
    r = _redirect_if_no_business(request)
    if r: return r
    sale = get_object_or_404(Sale, pk=pk, business=request.user.business)
    if request.method == "POST":
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=sale.product_id)
            product.stock += sale.quantity
            product.save(update_fields=["stock"])
            sale.delete()
        messages.success(request, "Sale deleted and stock restored.")
        return redirect("business:sale_list")
    return render(request, "business/sale_confirm_delete.html", {"sale": sale})


@login_required
def expense_list(request):
    r = _redirect_if_no_business(request)
    if r: return r
    business = request.user.business
    start = _parse_date(request.GET.get("start"))
    end = _parse_date(request.GET.get("end"))
    qs = Expense.objects.filter(business=business).order_by("-date", "-id")
    if start: qs = qs.filter(date__gte=start)
    if end: qs = qs.filter(date__lte=end)
    total = qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    return render(request, "business/expense_list.html", {
        "expenses": qs, "total": total,
        "start": request.GET.get("start", ""), "end": request.GET.get("end", ""),
    })


@login_required
def expense_add(request):
    r = _redirect_if_no_business(request)
    if r: return r
    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.business = request.user.business
            expense.save()
            messages.success(request, "Expense recorded.")
            return redirect("business:expense_list")
    else:
        form = ExpenseForm()
    return render(request, "business/expense_form.html", {"form": form})


@login_required
def expense_delete(request, pk):
    r = _redirect_if_no_business(request)
    if r: return r
    expense = get_object_or_404(Expense, pk=pk, business=request.user.business)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense deleted.")
        return redirect("business:expense_list")
    return render(request, "business/expense_confirm_delete.html", {"expense": expense})


# ---------------------------------------------------------------------------
# Admin Views
# ---------------------------------------------------------------------------
@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_dashboard(request):
    total_users = User.objects.count()
    total_businesses = Business.objects.count()
    pending_businesses = Business.objects.filter(is_approved=False)
    pending_requests = PartnershipRequest.objects.filter(status="Pending")
    recent_feedback = Feedback.objects.filter(is_resolved=False).order_by("-created_at")[:5]
    all_users = User.objects.all().order_by("-date_joined")

    context = {
        "total_users": total_users,
        "total_businesses": total_businesses,
        "pending_businesses": pending_businesses,
        "pending_requests": pending_requests,
        "recent_feedback": recent_feedback,
        "all_users": all_users,
    }
    return render(request, "business/admin_dashboard.html", context)

@login_required
@user_passes_test(lambda u: u.is_staff)
def approve_business(request, pk):
    """Allows admins to approve a business directly from the dashboard."""
    biz = get_object_or_404(Business, pk=pk)
    if request.method == "POST":
        biz.is_approved = True
        biz.save()
        messages.success(request, f"Business '{biz.name}' has been approved.")
    return redirect("business:admin_dashboard")