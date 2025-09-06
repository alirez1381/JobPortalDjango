from elasticsearch_dsl import Q

from django.shortcuts import get_object_or_404, redirect, render
from django.core.cache import cache
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from core.tasks import send_application_notification_to_employer_task
from core.views import send_application_notification_to_employer
from .documents import JobDocument
from .models import Job, Application
from .forms import JobForm, ApplicationForm
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger


def job_list_view(request):
    search_query = request.GET.get('search', '')
    location_filter = request.GET.get('location', '')
    page = int(request.GET.get('page', 1))


    cache_key = f"jobs:{search_query}:{location_filter}:{page}"
    page_obj = cache.get(cache_key)

    if not page_obj:

        search = JobDocument.search()


        search = search.filter("term", is_active=True)


        if search_query:
            search = search.query(
                "multi_match",
                query=search_query,
                fields=["title", "description", "requirements", "company"]
            )


        if location_filter:
            search = search.filter("term", location=location_filter)


        start = (page - 1) * 5
        end = page * 5
        response = search[start:end].execute()

        jobs = [hit.to_dict() for hit in response]

        paginator = Paginator(jobs, 5)
        try:
            page_obj = paginator.page(page)
        except PageNotAnInteger:
            page_obj = paginator.page(1)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages)


        cache.set(cache_key, page_obj, 60)


    active_locations = cache.get("active_locations")
    if not active_locations:
        loc_search = (
            JobDocument.search()
            .filter("term", is_active=True)
            .source(["location"])
            .execute()
        )
        active_locations = list(set([hit.location for hit in loc_search]))
        cache.set("active_locations", active_locations, 300)

    return render(request, 'jobs/job_list.html', {
        'page_obj': page_obj,
        'active_locations': active_locations,
        'search_query': search_query,
        'selected_location': location_filter,
    })


def job_list(request):
    search_query = request.GET.get("q", "")
    location = request.GET.get("location", "")
    contract_type = request.GET.get("contract_type", "")
    company = request.GET.get("company", "")
    experience = request.GET.get("experience", "")
    salary_range = request.GET.get("salary_range", "")

    must_queries = []
    filter_queries = []


    filter_queries.append(Q("term", status="active"))


    if search_query:
        must_queries.append(
            Q(
                "multi_match",
                query=search_query,
                fields=[
                    "title^3",
                    "description^2",
                    "requirements",
                    "company^2",
                    "location^2",
                    "contract_type"
                ],
                fuzziness="AUTO"
            )
        )


    if location:
        filter_queries.append(Q("term", **{"location.raw": location}))
    if contract_type:
        filter_queries.append(Q("term", **{"contract_type.raw": contract_type}))
    if company:
        filter_queries.append(Q("term", **{"company.raw": company}))


    if experience:
        must_queries.append(Q("match", requirements=experience))
    if salary_range:
        must_queries.append(Q("match", salary=salary_range))


    query = Q("bool", must=must_queries, filter=filter_queries)


    filtered_search = JobDocument.search().query(query).sort("-created_at")


    agg_search = JobDocument.search().filter("term", status="active")
    agg_search.aggs.bucket("locations", "terms", field="location.raw", size=50)
    agg_search.aggs.bucket("companies", "terms", field="company.raw", size=50)
    agg_search.aggs.bucket("contract_types", "terms", field="contract_type.raw", size=50)


    response = filtered_search.execute()
    agg_response = agg_search.execute()


    job_ids = [hit.meta.id for hit in response]
    jobs_queryset = Job.objects.filter(id__in=job_ids).order_by("-created_at")


    page = request.GET.get("page", 1)
    paginator = Paginator(jobs_queryset, 5)
    try:
        jobs_page = paginator.page(page)
    except PageNotAnInteger:
        jobs_page = paginator.page(1)
    except EmptyPage:
        jobs_page = paginator.page(paginator.num_pages)


    locations = [bucket.key for bucket in agg_response.aggregations.locations.buckets]
    companies = [bucket.key for bucket in agg_response.aggregations.companies.buckets]
    contract_types = [bucket.key for bucket in agg_response.aggregations.contract_types.buckets]

    return render(
        request,
        "jobs/job_list.html",
        {
            "jobs": jobs_page,
            "search_query": search_query,
            "location": location,
            "contract_type": contract_type,
            "company": company,
            "experience": experience,
            "salary_range": salary_range,
            "paginator": paginator,
            "page_obj": jobs_page,
            "locations": locations,
            "companies": companies,
            "contract_types": contract_types,
        },
    )


@login_required
def apply_to_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)


    if request.user.is_employer:
        messages.error(request, "Employers cannot apply for job postings.")
        return redirect('job_detail', job_id=job.id)

    if request.method == 'POST':
        if Application.objects.filter(job=job, seeker=request.user).exists():
            messages.warning(request, "You have already applied for this job posting.")
            return redirect('job_detail', job_id=job.id)

        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.seeker = request.user
            application.job = job
            application.save()
           # send_application_notification_to_employer(job.employer.email, job, request.user)
            send_application_notification_to_employer_task.delay(job.employer.email, job.id, request.user.id)

            messages.success(request, "Your application has been successfully submitted.")
            return redirect('job_detail', job_id=job.id)
    else:
        form = ApplicationForm()

    return render(request, 'jobs/apply.html', {'form': form, 'job': job})


def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    return render(request, 'jobs/job_detail.html', {'job': job})

def application_detail(request, pk):
    application = get_object_or_404(Application, pk=pk)
    return render(request, "jobs/application_detail.html", {"application": application})