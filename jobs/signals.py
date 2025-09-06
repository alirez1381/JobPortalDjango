from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Job
from .documents import JobDocument

@receiver(post_save, sender=Job)
def update_job_in_es(sender, instance, **kwargs):
    if instance.is_active:
        JobDocument().update(instance)
    else:
        JobDocument().delete(instance)

@receiver(post_delete, sender=Job)
def delete_job_from_es(sender, instance, **kwargs):
    JobDocument().delete(instance)
