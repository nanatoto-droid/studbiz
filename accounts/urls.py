# accounts/urls.py
from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("setup-business/", views.setup_business, name="setup_business"),
    path("profile/", views.profile_view, name="profile"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
        path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-dashboard/approve/<int:pk>/", views.approve_business, name="approve_business"),

]