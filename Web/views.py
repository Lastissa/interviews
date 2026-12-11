from django.shortcuts import render
from django.views import View
from django.http import JsonResponse
from .models import PollingUnit

from django.db import connection, reset_queries

class Home(View):
    def get(self, request):
        reset_queries()
        result = PollingUnit.objects.all()
        polling_unit_names = [i for i in result]
        print(connection.queries)
        return JsonResponse(data={'data': polling_unit_names}, safe=False)
        return render(request, 'web/index.html')