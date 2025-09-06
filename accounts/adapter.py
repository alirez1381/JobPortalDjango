from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def save_user(self, request, sociallogin, form=None):
        user = sociallogin.user
        user._skip_inactive = True  # prevent forcing inactive
        user = super().save_user(request, sociallogin, form)
        user.is_active = True
        role = request.session.get("role")
        print(">>> role in adapter:", role)
        if role == "employer":
            user.is_employer = True
        elif role == "seeker":
            user.is_seeker = True

        if "role" in request.session:
            del request.session["role"]

        user.save()
        return user

