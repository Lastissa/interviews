from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views import View

from .models import *

from .service import _build_polling_unit, build_context


class Home(View):
    def get(self, request):
        
        return render(request, "web/index.html", build_context())

    def post(self, request):
        return create_polling_unit(request)


def polling_unit_result(request):
    context = build_context("polling-unit")
    polling_unit_id = request.GET.get("polling_unit")
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if polling_unit_id:
        try:
            polling_unit = _build_polling_unit().get(uniqueid=polling_unit_id)
        except PollingUnit.DoesNotExist:
            if is_ajax:
                return JsonResponse({"error": "Polling Unit Does Not Exist."}, status=404)
            messages.error(request, "Polling Unit Does Not Exist.")
        else:
            context["selected_polling_unit"] = polling_unit
            context["pu_results"] = AnnouncedPuResults.objects.filter(
                polling_unit_uniqueid=str(polling_unit.uniqueid)
            ).order_by("party_abbreviation")
            if is_ajax:
                return JsonResponse({
                    "polling_unit": {
                        "name": polling_unit.polling_unit_name or "Polling Unit",
                        "number": polling_unit.polling_unit_number or "Not available",
                    },
                    "results": [
                        {"party": result.party_abbreviation, "score": result.party_score}
                        for result in context["pu_results"]
                    ],
                })

    return render(request, "web/index.html", context)


def lga_result(request):
    context = build_context("lga")
    lga_id = request.GET.get("lga")
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if lga_id:
        try:
            lga = Lga.objects.get(lga_id=lga_id, state_id=25)
        except (Lga.DoesNotExist, ValueError):
            if is_ajax:
                return JsonResponse({"error": "The selected LGA could not be found."}, status=404)
            messages.error(request, "The selected LGA could not be found.")
        else:
            polling_unit_ids = list(
                PollingUnit.objects.filter(lga_id=lga.lga_id).values_list(
                    "uniqueid", flat=True
                )
            )
            context["selected_lga"] = lga
            context["lga_results"] = (
                AnnouncedPuResults.objects.filter(
                    polling_unit_uniqueid__in=[
                        str(uniqueid) for uniqueid in polling_unit_ids
                    ]
                )
                .values("party_abbreviation")
                .annotate(total=Sum("party_score"))
                .order_by("party_abbreviation")
            )
            if is_ajax:
                return JsonResponse({
                    "lga": lga.lga_name,
                    "results": [
                        {"party": result["party_abbreviation"], "total": result["total"]}
                        for result in context["lga_results"]
                    ],
                })

    return render(request, "web/index.html", context)


def ward_options(request):
    lga_id = request.GET.get("lga")
    if not lga_id:
        return JsonResponse([], safe=False)

    try:
        lga = Lga.objects.get(lga_id=lga_id, state_id=25)
    except (Lga.DoesNotExist, ValueError):
        return JsonResponse([], safe=False)

    wards = Ward.objects.filter(lga_id=lga.lga_id).order_by("ward_name")
    return JsonResponse([
        {"id": ward.uniqueid, "name": ward.ward_name}
        for ward in wards
    ], safe=False)


def polling_unit_options(request):
    search = request.GET.get("q", "").strip()
    polling_units = PollingUnit.objects.all()

    if search:
        polling_units = polling_units.filter(
            Q(polling_unit_name__icontains=search)
            | Q(polling_unit_number__icontains=search)
        )

    polling_units = polling_units.order_by("polling_unit_name")[:50]
    return JsonResponse([
        {
            "id": unit.uniqueid,
            "name": unit.polling_unit_name or "Unnamed unit",
            "number": unit.polling_unit_number or "No number",
        }
        for unit in polling_units
    ], safe=False)


def lga_options(request):
    search = request.GET.get("q", "").strip()
    lgas = Lga.objects.filter(state_id=25)

    if search:
        lgas = lgas.filter(lga_name__icontains=search)

    lgas = lgas.order_by("lga_name")
    return JsonResponse([
        {"id": lga.lga_id, "name": lga.lga_name}
        for lga in lgas
    ], safe=False)


def create_polling_unit(request):
    if request.method != "POST":
        return redirect("web:home")
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    lga_id = request.POST.get("lga")
    ward_id = request.POST.get("ward")
    polling_unit_id = request.POST.get("polling_unit_id")
    polling_unit_number = request.POST.get("polling_unit_number", "").strip()
    polling_unit_name = request.POST.get("polling_unit_name", "").strip()
    polling_unit_description = request.POST.get(
        "polling_unit_description", ""
    ).strip()

    try:
        lga = Lga.objects.get(lga_id=lga_id, state_id=25)
        ward = Ward.objects.get(uniqueid=ward_id, lga_id=lga.lga_id)
        polling_unit_id = int(polling_unit_id)
    except (Lga.DoesNotExist, Ward.DoesNotExist, TypeError, ValueError):
        if is_ajax:
            return JsonResponse({"error": "Select a valid Delta State LGA and ward."}, status=400)
        messages.error(request, "Select a valid Delta State LGA and ward.")
        return redirect("web:home")

    if not polling_unit_number or not polling_unit_name:
        if is_ajax:
            return JsonResponse({"error": "Polling unit number and name are required."}, status=400)
        messages.error(request, "Polling unit number and name are required.")
        return redirect("web:home")

    party_scores = []
    parties = Party.objects.all().order_by("partyid")
    for party in parties:
        raw_score = request.POST.get(f"party_{party.partyid}", "").strip()
        if raw_score == "":
            if is_ajax:
                return JsonResponse({"error": f"Enter a score for {party.partyid}."}, status=400)
            messages.error(request, f"Enter a score for {party.partyid}.")
            return redirect("web:home")
        try:
            score = int(raw_score)
        except ValueError:
            if is_ajax:
                return JsonResponse({"error": f"Score for {party.partyid} must be a whole number."}, status=400)
            messages.error(request, f"Score for {party.partyid} must be a whole number.")
            return redirect("web:home")
        if score < 0:
            if is_ajax:
                return JsonResponse({"error": f"Score for {party.partyid} cannot be negative."}, status=400)
            messages.error(request, f"Score for {party.partyid} cannot be negative.")
            return redirect("web:home")
        party_scores.append((party.partyid, score))

    try:
        with transaction.atomic():
            polling_unit = PollingUnit.objects.create(
                polling_unit_id=polling_unit_id,
                ward_id=ward.ward_id,
                lga_id=lga.lga_id,
                uniquewardid=ward.uniqueid,
                polling_unit_number=polling_unit_number,
                polling_unit_name=polling_unit_name,
                polling_unit_description=polling_unit_description,
                entered_by_user="web",
                date_entered=timezone.now().strftime("%Y-%m-%d %H:%M:%S"),
                user_ip_address=request.META.get("REMOTE_ADDR", ""),
            )
            AnnouncedPuResults.objects.bulk_create(
                [
                    AnnouncedPuResults(
                        polling_unit_uniqueid=str(polling_unit.uniqueid),
                        party_abbreviation=party_id,
                        party_score=score,
                        entered_by_user="web",
                        date_entered=timezone.now(),
                        user_ip_address=request.META.get("REMOTE_ADDR", ""),
                    )
                    for party_id, score in party_scores
                ]
            )
    except Exception:
        if is_ajax:
            return JsonResponse({"error": "The polling unit could not be saved. Check the entered details."}, status=500)
        messages.error(request, "The polling unit could not be saved. Check the entered details.")
        return redirect("web:home")

    if is_ajax:
        return JsonResponse({
            "success": f"{polling_unit_name} was added with results for {len(party_scores)} parties.",
            "polling_unit_id": polling_unit.uniqueid,
        })

    messages.success(
        request,
        f"{polling_unit_name} was added with results for {len(party_scores)} parties.",
    )
    return redirect("web:home")