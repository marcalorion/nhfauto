from django.db import connection
from django.http import HttpResponse


def robots_txt(request):
    """robots.txt com a localização do sitemap."""
    linhas = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /admin/',
        'Disallow: /integracoes/',
        'Disallow: /healthz/',
        'Disallow: /up/',
        f'Sitemap: {request.scheme}://{request.get_host()}/sitemap.xml',
    ]
    return HttpResponse('\n'.join(linhas) + '\n', content_type='text/plain')


def ping(request):
    """Keep-alive do Render que NÃO toca no banco — assim mantém o serviço
    web acordado sem gastar as horas de compute do Neon. Use ESTE endpoint
    no pingador (UptimeRobot/cron-job.org), não o /healthz/."""
    return HttpResponse('ok', content_type='text/plain')


def healthz(request):
    """Health-check leve. Faz um toque mínimo no banco (acorda o Neon) e
    responde rápido. Serve para keep-alive e monitoramento de uptime."""
    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        return HttpResponse('ok', content_type='text/plain')
    except Exception:
        return HttpResponse('db-error', content_type='text/plain', status=503)
