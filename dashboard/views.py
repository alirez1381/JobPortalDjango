from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from core.views import send_application_status_update_to_seeker
from jobs.models import Job, Application
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from jobs.forms import JobForm, ApplicationForm, ApplicationStatusForm
from core.tasks import send_application_status_update_to_seeker_task


# Employer-views********************
@login_required
def employer_dashboard(request):
    if not request.user.is_employer:
        return render(request, '403.html')

    jobs = Job.objects.filter(employer=request.user)
    applications = Application.objects.filter(job__in=jobs)
    active_count = jobs.filter(status='active').count()
    pending_count = jobs.filter(status='pending').count()
    expired_count = jobs.filter(status='expired').count()
    return render(request, 'dashboard/employer/employer_dashboard.html', {
        'jobs': jobs,
        'applications': applications,
        'active_count': active_count,
        'pending_count': pending_count,
        'expired_count': expired_count,
    })


class EmployerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_employer


class EmployerJobListView(LoginRequiredMixin, EmployerRequiredMixin, ListView):
    model = Job
    template_name = 'dashboard/employer/employer_job_list.html'

    def get_queryset(self):
        return Job.objects.filter(employer=self.request.user)


def create_job(request):
    form = JobForm()
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.employer = request.user
            job.save()
            return redirect('employer_dashboard')
    return render(request, 'dashboard/employer/job_form.html', {'form': form})


class EmployerJobUpdateView(LoginRequiredMixin, EmployerRequiredMixin, UpdateView):
    model = Job
    form_class = JobForm
    template_name = 'dashboard/employer/job_form.html'
    success_url = reverse_lazy('employer_dashboard')

    def get_queryset(self):
        return Job.objects.filter(employer=self.request.user)


class EmployerJobDeleteView(LoginRequiredMixin, EmployerRequiredMixin, DeleteView):
    model = Job
    template_name = 'dashboard/employer/job_confirm_delete.html'
    success_url = reverse_lazy('employer_dashboard')

    def get_queryset(self):
        return Job.objects.filter(employer=self.request.user)


@login_required
def job_applications(request, job_id):
    job = get_object_or_404(Job, id=job_id, employer=request.user)

    applications = Application.objects.filter(job=job).select_related('seeker')

    return render(request, 'dashboard/employer/job_applications.html', {
        'job': job,
        'applications': applications
    })

@login_required
def update_application_status(request, application_id):
    application = get_object_or_404(Application, id=application_id, job__employer=request.user)

    if request.method == "POST":
        old_status = application.status
        form = ApplicationStatusForm(request.POST, instance=application)
        if form.is_valid():
            updated_app = form.save()
            if old_status != updated_app.status:  # only send email if status actually changed
                send_application_status_update_to_seeker_task.delay(
                    updated_app.seeker.email,
                    updated_app.id
                )
            return redirect('job-applications', job_id=application.job.id)
    else:
        form = ApplicationStatusForm(instance=application)

    return render(request, "dashboard/employer/update_application_status.html", {
        "form": form,
        "application": application
    })


# Seeker-views********************

def seeker_dashboard(request):
    if not request.user.is_seeker:
        return render(request, 'dashboard/access_denied.html')

    pending_applications= Application.objects.filter(seeker=request.user).filter(status='pending').count()
    accepted_applications= Application.objects.filter(seeker=request.user).filter(status='accepted').count()
    rejected_applications= Application.objects.filter(seeker=request.user).filter(status='rejected').count()

    applications = Application.objects.filter(seeker=request.user).select_related('job')
    return render(request, 'dashboard/seeker/seeker_dashboard.html', {
        'applications': applications,
        'pending_applications': pending_applications,
        'accepted_applications': accepted_applications,
        'rejected_applications': rejected_applications,
    })
