import os
from django.db.models import Q
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import UpdateView, DetailView
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from jobs.models import Job
from .forms import CustomUserRegistrationForm, UserProfileForm
from django.contrib import messages
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator

from .models import CustomUser, UserProfile
from .serializers import RegisterSerializer
from allauth.socialaccount.providers.google.views import oauth2_login as google_login
User = get_user_model()

# Register API
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            "user": serializer.data,
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)

def register(request):
    if request.method == 'POST':
        form = CustomUserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            send_verification_email(user, request)
            messages.success(request, "Registration was successful. Please check your email to verify your account.")
            return redirect('login')
    else:
        form = CustomUserRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_user(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome, {user.username}!")


            if hasattr(user, 'is_employer') and user.is_employer:
                return redirect('employer_dashboard')
            elif hasattr(user, 'is_seeker') and user.is_seeker:
                return redirect('seeker_dashboard')
            else:
                return redirect('home')

        else:
            messages.error(request,
"The username or password is incorrect.")
            return render(request, 'accounts/login.html')

    return render(request, 'accounts/login.html')


def logout_user(request):
    logout(request)
    messages.success(request, "You have successfully logged out.")
    return redirect('login')



def render_home(request):
    query = request.GET.get('q', '')
    jobs = Job.objects.filter(status='active').order_by('-created_at')[:12]

    if query:
        jobs = Job.objects.filter(title__icontains=query)[:12]  # filter before slicing

    paginator = Paginator(jobs, 3)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return render(request, 'partials/job_cards_and_pagination.html', {
            'page_obj': page_obj,
            'query': query
        })

    return render(request, 'home.html', {'page_obj': page_obj, 'query': query})




def send_verification_email(user, request):
    current_site = get_current_site(request)
    subject = 'Activate your account'
    message = render_to_string('accounts/email_verification.html', {
        'user': user,
        'domain': current_site.domain,
        'uid': urlsafe_base64_encode(force_bytes(user.pk)),
        'token': default_token_generator.make_token(user),
    })
    user.email_user(subject, message)


def activate_user(request, uid, token):
    try:
        uid = urlsafe_base64_decode(uid).decode()
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        messages.success(request, "Your account has been successfully activated!")
        return redirect('home')
    else:
        return render(request, 'accounts/activation_invalid.html')

class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = UserProfile
    form_class = UserProfileForm
    template_name = "accounts/profile_edit.html"
    success_url = reverse_lazy("profile-edit")

    def get_object(self):
        return self.request.user.profile

class PublicProfileView(DetailView):
    model = UserProfile
    template_name = "accounts/user_profile.html"
    context_object_name = "profile_user"
    slug_field = "user__username"
    slug_url_kwarg = "username"



def is_employer(user):
    return user.is_authenticated and user.groups.filter(name="employer").exists()

@login_required
@user_passes_test(is_employer)
def download_resume(request, username):
    profile_user = get_object_or_404(CustomUser, username=username)
    resume = profile_user.profile.resume
    if not resume:
        return HttpResponseForbidden("No resume available")

    filepath = resume.path
    return FileResponse(open(filepath, "rb"), as_attachment=True, filename=os.path.basename(filepath))

def google_signup_as_employer(request):
    request.session["role"] = "employer"
    print(">>> stored role:", request.session["role"])
    return redirect("google_login")

def google_signup_as_seeker(request):
    request.session["role"] = "seeker"
    print(">>> stored role:", request.session["role"])
    return redirect("google_login")



def user_profile(request, user_id):
    user = get_object_or_404(User, id=user_id)
    profile = getattr(user, "profile", None)  # profile may not exist yet

    return render(request, "accounts/user_profile.html", {
        "user_obj": user,
        "profile": profile,
    })


# profiles/views.py
@login_required
def edit_profile(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect("/")  # adjust as needed
    else:
        form = UserProfileForm(instance=profile)

    return render(request, "accounts/profile_edit.html", {
        "form": form,
        "profile": profile,
    })
