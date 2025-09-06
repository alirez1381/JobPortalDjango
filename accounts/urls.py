from django.urls import path
from . import views
from .views import ProfileUpdateView, PublicProfileView, download_resume,edit_profile
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from .views import RegisterView
urlpatterns = [
    path('register/', views.register, name='register'),
    path('login', views.login_user, name='login'),
    path('home/',views.render_home, name='home' ),
    path('/logout',views.logout_user, name='logout'),
    path("google/employer/", views.google_signup_as_employer, name="google_signup_as_employer"),
    path("google/seeker/", views.google_signup_as_seeker, name="google_signup_as_seeker"),
    path('activate/<uid>/<token>/', views.activate_user, name='activate'),
    path("profile/edit/", edit_profile, name="profile-edit"),
    #path("profile/<slug:username>/", PublicProfileView.as_view(), name="profile-detail"),
    path("profile/<slug:username>/resume/", download_resume, name="download-resume"),

    path("profile/<int:user_id>/", views.user_profile, name="user_profile"),
]
