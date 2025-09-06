from django.contrib.sites.shortcuts import get_current_site
from django.http import request

current_site = get_current_site(request)