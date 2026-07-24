from .models import ConfigSite


def site_config(request):
    return {'site': ConfigSite.get()}
