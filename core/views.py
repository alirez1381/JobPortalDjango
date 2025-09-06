import redis_client
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from celery import shared_task



def send_application_notification_to_employer(employer_email, job, seeker):
    subject = "New application for your job position."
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


def send_application_status_update_to_seeker(seeker_email, application):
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
        None,  # uses DEFAULT_FROM_EMAIL from settings.py
        [seeker_email],
        html_message=html_message
    )

def check_rate_limit(user_id):
    key = f"user:{user_id}:requests"
    count = redis_client.incr(key)
    if count == 1:
        redis_client.expire(key, 60)  # reset after 60s
    if count > 10:
        raise Exception("Too many requests")
