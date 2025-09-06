from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.shortcuts import render
from django.utils.http import urlsafe_base64_decode
from rest_framework import generics, status, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.generics import get_object_or_404, RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken, Token
from core.tasks import send_application_notification_to_employer_task
from accounts.models import CustomUser
from accounts.serializers import RegisterSerializer
from jobs.models import Application, Job


User = get_user_model()


class JobSerializer(serializers.ModelSerializer):
    employer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Job
        fields = [
            "id",
            "title",
            "company",
            "description",
            "contract_type",
            "location",
            "salary",
            "requirements",
            "website",
            "contact_email",
            "created_at",
            "status",
            "image",
            "is_active",
            "employer",
        ]


class ApplicationSerializer(serializers.ModelSerializer):
    seeker = serializers.StringRelatedField(read_only=True)
    job = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Application
        fields = [
            "id",
            "job",
            "seeker",
            "resume",
            "cover_letter",
            "applied_at",
            "status",
        ]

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

@api_view(['POST'])
def api_login(request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                "message": f"Welcome, {user.username}!",
                "token": token.key,
                "is_employer": getattr(user, 'is_employer', False),
                "is_seeker": getattr(user, 'is_seeker', False),
            }, status=status.HTTP_200_OK)

        return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_logout(request):
    request.user.auth_token.delete()
    return Response({"message": "Logged out successfully"}, status=status.HTTP_200_OK)

@api_view(['GET'])
def api_activate_user(request, uid, token):
    try:
        uid = urlsafe_base64_decode(uid).decode()
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        return Response({"message": "Account activated successfully"}, status=status.HTTP_200_OK)

    return Response({"error": "Invalid activation link"}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_apply_to_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    if request.user.is_employer:
        return Response({"error": "Employers cannot apply for jobs."},
                        status=status.HTTP_403_FORBIDDEN)

    if Application.objects.filter(job=job, seeker=request.user).exists():
        return Response({"warning": "You have already applied to this job."},
                        status=status.HTTP_400_BAD_REQUEST)

    serializer = ApplicationSerializer(data=request.data)
    if serializer.is_valid():
        application = serializer.save(seeker=request.user, job=job)
        send_application_notification_to_employer_task.delay(job.employer.email, job.id, request.user.id)
        return Response(ApplicationSerializer(application).data,
                        status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class JobDetailView(RetrieveAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    lookup_field = "id"

class ApplicationDetailView(RetrieveAPIView):
    queryset = Application.objects.all()
    serializer_class = ApplicationSerializer
    lookup_field = "pk"
