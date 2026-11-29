# accounts/views.py
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from .forms import RegisterForm, LoginForm, SetupBusinessForm, ProfileForm, FeedbackForm
from business.models import Business
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from business.models import Business
from network.models import Feedback
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from network.models import PartnershipRequest, Feedback

def home(request):
    """Public homepage for guests; redirect logged-in users."""
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("/admin/")
        if hasattr(request.user, "business"):
            return redirect("business:dashboard")
        return redirect("network:directory")

    featured = (
        Business.objects.filter(is_approved=True)
        .order_by("-created_at")[:9]
    )
    total_approved = Business.objects.filter(is_approved=True).count()
    return render(request, "home.html", {
        "featured": featured,
        "total_approved": total_approved,
    })


def register(request):
    """Create only the User, log them in, and send them to the directory."""
    if request.user.is_authenticated:
        return redirect("business:dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=data["username"],
                        password=data["password"],
                        first_name=data["first_name"],
                        last_name=data["last_name"],
                    )
            except Exception:
                messages.error(request, "Registration failed. Please try again.")
                return render(request, "accounts/register.html", {"form": form})

            login(request, user)
            messages.success(
                request,
                "Account created. You can browse the directory now, "
                "and set up your business whenever you're ready.",
            )
            return redirect("network:directory")
    else:
        form = RegisterForm()

    # THIS is the missing line that was causing the error:
    return render(request, "accounts/register.html", {"form": form})

@login_required
def setup_business(request):
    """Create the user's Business. Optional — users may skip and come back later."""
    if hasattr(request.user, "business"):
        return redirect("business:dashboard")

    if request.method == "POST":
        form = SetupBusinessForm(request.POST, request.FILES)
        if form.is_valid():
            biz = form.save(commit=False)
            biz.owner = request.user
            biz.is_approved = False
            biz.save()
            messages.success(
                request,
                "Business created. It is now pending approval by an administrator.",
            )
            return redirect("business:dashboard")
    else:
        form = SetupBusinessForm()

    return render(request, "accounts/setup_business.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("business:dashboard")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_active:
                messages.error(request, "This account has been deactivated.")
                return render(request, "accounts/login.html", {"form": form})
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}.")
            
            # --- CHANGE HERE: Direct staff to the custom dashboard ---
            if user.is_staff:
                return redirect("business:admin_dashboard")
                
            if not hasattr(user, "business"):
                return redirect("network:directory")
            return redirect("business:dashboard")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()

    return render(request, "accounts/login.html", {"form": form})

def logout_view(request):
    if request.method == "POST" or request.user.is_authenticated:
        logout(request)
        messages.info(request, "You have been logged out.")
    return redirect("accounts:login")

@login_required
def profile_view(request):
    """Universal profile view for admins, buyers, and business owners."""
    user = request.user
    business = getattr(user, "business", None)

    # 1. Admin/Staff Profile
    if user.is_staff:
        return render(request, "accounts/profile_admin.html", {"user": user})

    # 2. Business Owner Profile (Editing)
    if business is not None:
        if request.method == "POST":
            form = ProfileForm(request.POST, request.FILES, instance=business)
            if form.is_valid():
                obj = form.save(commit=False)
                if "image" in request.FILES:
                    from django.utils import timezone
                    obj.image_uploaded_at = timezone.now()
                obj.save()
                messages.success(request, "Business profile updated.")
                return redirect("accounts:profile")
        else:
            form = ProfileForm(instance=business)
        return render(request, "accounts/profile_owner.html", {"form": form, "business": business})

    # 3. Plain Student / Buyer Profile (No business yet)
    return render(request, "accounts/profile_buyer.html", {"user": user})

def about(request):
    """Information page about the platform."""
    return render(request, "about.html")

def contact(request):
    """Public feedback and contact page."""
    if request.method == "POST":
        form = FeedbackForm(request.POST)
        if form.is_valid():
            Feedback.objects.create(
                name=form.cleaned_data["name"],
                email=form.cleaned_data["email"],
                message=form.cleaned_data["message"]
            )
            messages.success(request, "Thank you! Your feedback has been received and will be reviewed by the admin.")
            return redirect("accounts:contact")
    else:
        form = FeedbackForm()

    return render(request, "contact.html", {"form": form})

login_required
@user_passes_test(lambda u: u.is_staff)
def admin_dashboard(request):
    """A custom dashboard for staff to manage the platform."""
    total_users = User.objects.count()
    total_businesses = Business.objects.count()
    pending_businesses = Business.objects.filter(is_approved=False)
    
    # NEW: Get partnership requests and feedback
    pending_requests = PartnershipRequest.objects.filter(status="Pending")
    recent_feedback = Feedback.objects.filter(is_resolved=False).order_by("-created_at")[:5]

    context = {
        "total_users": total_users,
        "total_businesses": total_businesses,
        "pending_businesses": pending_businesses,
        "pending_requests": pending_requests,
        "recent_feedback": recent_feedback,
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