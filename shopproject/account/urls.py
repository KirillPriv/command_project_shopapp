from django.contrib.auth.views import LoginView
from django.urls import path

from .views import (
    AnonymousPasswordResetCompleteView,
    AnonymousPasswordResetConfirmView,
    AnonymousPasswordResetDoneView,
    AnonymousPasswordResetView,
    Logout,
    RegisterView,
    SellerDashboardView,
    SellerDetailView,
    ShowPersonalAccountPage,
    ShowProfilePageView,
)

app_name = "account"
urlpatterns = [
    path(
        "login/",
        LoginView.as_view(
            template_name="account/login.html",
            redirect_authenticated_user=True,
            # эта опция нужна для того чтобы аутентифицированному пользователю не нужно было снова вводить логин и пароль
        ),
        name="login",
    ),
    path("logout/", Logout.as_view(), name="logout"),
    path("register/", RegisterView.as_view(), name="register"),
    path(
        "password-reset/", AnonymousPasswordResetView.as_view(), name="password_reset"
    ),
    path(
        "password-reset/done/",
        AnonymousPasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        AnonymousPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        AnonymousPasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("seller/<uuid:pk>/", SellerDetailView.as_view(), name="seller_detail"),
    path("seller/dashboard/", SellerDashboardView.as_view(), name="seller_dashboard"),
    path("<pk>/", ShowPersonalAccountPage.as_view(), name="personal_account"),
    path("profile/<pk>/", ShowProfilePageView.as_view(), name="profile"),
]
