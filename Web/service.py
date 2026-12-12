# This file handles logic and processing 

from Web.models import *
from django.core.cache import cache

def build_context(active_tab="polling-unit"):
    """I used this to build the database query needed for the ui and store it in cache"""

    data = cache.get('data')
    if not data:
        print('A NEW HEAVY DB QUERY WAS MADE')
        data = {
                "active_tab": active_tab,
                "polling_units": _build_polling_unit(),
                "lgas": _build_lga(),
                "wards": _build_ward(),
                "parties": _build_party(),
            }

    
    if 'debug'== 'debug': # i am testing here
        for i in data.keys():
            value = data[i]
            if type(value) == type(''):
                pass# print(value)
                
            else: 
                _ = list(value)
                if i == 'polling_units':
                    pollingUnitNames = [i.polling_unit_name for i in _]
                    # print(pollingUnitNames)
                elif i == 'lgas': 
                    LgaNames = [i.lga_name for i in _]
                    # print(LgaNames)
                elif i == 'wards': 
                    wardNames = [i.ward_name for i in _]
                    # print(wardNames)
                elif i == 'parties': 
                    partyNames = [i.partyname for i in _]
                    # print(partyNames)
                # print('\n\n')
                
        data["polling_units_names"] = pollingUnitNames
        data['LgaNames'] = LgaNames
        data['wardNames'] = wardNames
        data['partyNames'] = partyNames
    return data


def _build_polling_unit():
    data = cache.get('pu_cache')
    if not data:
        print('PU CACHE SET')
        data = PollingUnit.objects.select_related().order_by("polling_unit_name")
        cache.set('pu_cache', data)
    print(type(data))
    return data

def _build_lga():
    data = cache.get('lga_cache')
    if not data:
        print('LGA CACHE SET')
        data = Lga.objects.filter(state_id=25).order_by("lga_name")
        cache.set('lga_cache', data)
    return data

def _build_ward():
    data = cache.get('ward_cache')
    if not data:
        data = Ward.objects.filter(lga_id__in=Lga.objects.filter(state_id=25).values("lga_id")).order_by("ward_name")
        cache.set('word_cache', data)
        print('WARD SET')
    return data

def _build_party():
    data = cache.get('party_cache')
    if not data:
        data = Party.objects.all().order_by("partyid")
        cache.set('party_cache', data)
        print('PARTY CACHE SET')
    return data
