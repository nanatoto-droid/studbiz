# accounts/views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction

from .forms import RegisterForm, LoginForm, SetupBusinessForm, ProfileForm
from business.models import Business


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
    """Authenticate. Refuse deactivated accounts. Staff go to /admin/."""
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
            if user.is_staff:
                return redirect("/admin/")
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
    """View or edit the owner's business profile. Shows a prompt if none yet."""
    business = getattr(request.user, "business", None)

    if business is None:
        if request.user.is_staff:
            messages.info(request, "Staff accounts use the admin site for management.")
            return redirect("/admin/")
        return render(request, "accounts/profile_no_business.html")

    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=business)
        if form.is_valid():
            obj = form.save(commit=False)
            if "image" in request.FILES:
                from django.utils import timezone
                obj.image_uploaded_at = timezone.now()
            obj.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=business)

    return render(request, "accounts/profile.html", {"form": form, "business": business})

def about(request):
    """Information page about the platform."""
    return render(request, "about.html")