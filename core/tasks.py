# jobs/tasks.py
from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags


@shared_task
def send_application_notification_to_employer_task(employer_email, job_id, seeker_id):
    from jobs.models import Job
    from accounts.models import CustomUser  # یا مدل Seeker اگه جداست

    job = Job.objects.get(id=job_id)
    seeker = CustomUser.objects.get(id=seeker_id)

    subject = 'درخواست جدید برای موقعیت شغلی شما'
    html_message = render_to_string('emails/application_received.html', {
        'job': job,
        'seeker': seeker,
    })
    plain_message = strip_tags(html_message)

    send_mail(
        subject,
        plain_message,
        None,
        [employer_email],
        html_message=html_message
    )


@shared_task
def send_application_status_update_to_seeker_task(seeker_email, application_id):
    from jobs.models import Application

    application = Application.objects.get(id=application_id)

    subject = "Your job application status has been updated"
    html_message = render_to_string("emails/application_status_update.html", {
        "application": application,
        "job": application.job,
        "status": application.get_status_display(),
    })
    plain_message = strip_tags(html_message)

    send_mail(
        subject,
        plain_message,
        None,
        [seeker_email],
        html_message=html_message
    )
