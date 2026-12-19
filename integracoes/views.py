from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import MercadoLivreConfig
from . import mercadolivre as ml


def _callback_uri(request):
    """URL de redirecionamento OAuth — precisa bater EXATAMENTE com a
    registrada no app do Mercado Livre."""
    return request.build_absolute_uri(reverse('integracoes:ml_callback'))


@staff_member_required
def ml_connect(request):
    config = MercadoLivreConfig.get()
    if not config.client_id:
        messages.error(request, 'Preencha o App ID e o Client Secret antes de conectar.')
        return redirect('admin:integracoes_mercadolivreconfig_change', 1)
    return redirect(ml.build_authorize_url(config, _callback_uri(request)))


@staff_member_required
def ml_callback(request):
    config = MercadoLivreConfig.get()
    erro = request.GET.get('error')
    code = request.GET.get('code')
    if erro:
        messages.error(request, f'Autorização negada pelo Mercado Livre: {erro}')
        return redirect('admin:integracoes_mercadolivreconfig_change', 1)
    if not code:
        messages.error(request, 'Callback sem "code" do Mercado Livre.')
        return redirect('admin:integracoes_mercadolivreconfig_change', 1)
    try:
        ml.exchange_code(config, code, _callback_uri(request))
        messages.success(request, f'Conectado ao Mercado Livre! Vendedor {config.seller_id}.')
    except ml.MLError as e:
        messages.error(request, f'Falha ao conectar: {e}')
    return redirect('admin:integracoes_mercadolivreconfig_change', 1)


@staff_member_required
def ml_sync_now(request):
    """Sincronização manual disparada pelo botão do admin."""
    config = MercadoLivreConfig.get()
    try:
        resumo = ml.sync(config)
        messages.success(request, f'Sincronização concluída: {resumo["resumo"]}.')
    except ml.MLError as e:
        messages.error(request, f'Erro na sincronização: {e}')
    return redirect('admin:integracoes_mercadolivreconfig_change', 1)


@staff_member_required
@require_POST
def ml_limpar(request):
    """Remove permanentemente os carros despublicados vindos do ML (limpeza
    de duplicados). POST + CSRF do admin — não é acionável por link/GET."""
    removidos = ml.limpar_despublicados()
    return JsonResponse({'ok': True, 'removidos': removidos,
                         'msg': f'{removidos} carro(s) despublicado(s) do Mercado Livre removido(s).'})


@csrf_exempt
def ml_sync_cron(request):
    """Endpoint para agendador externo grátis (GitHub Actions / cron-job.org).
    Protegido por um segredo: /integracoes/ml/sync/?token=SEGREDO"""
    config = MercadoLivreConfig.get()
    token = request.GET.get('token') or request.headers.get('X-Sync-Token')
    if not config.cron_secret or token != config.cron_secret:
        return JsonResponse({'ok': False, 'error': 'token inválido'}, status=403)
    try:
        resumo = ml.sync(config)
        return JsonResponse({'ok': True, **resumo})
    except ml.MLError as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=502)
