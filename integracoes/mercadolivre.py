"""
Cliente de integração com o Mercado Livre (fluxo B: ML → site).

Autentica via OAuth 2.0, lê os anúncios do próprio vendedor e faz *upsert*
no estoque (model Carro/FotoCarro). Sentido único: apenas importa do ML.
"""
import re
import unicodedata
from datetime import timedelta

import requests
from django.core.files.base import ContentFile
from django.utils import timezone
from django.utils.text import slugify

from veiculos.models import Carro, FotoCarro

API = 'https://api.mercadolibre.com'
AUTH_URL = 'https://auth.mercadolivre.com.br/authorization'
TOKEN_URL = f'{API}/oauth/token'
TIMEOUT = 30


class MLError(Exception):
    pass


# ── OAuth ────────────────────────────────────────────────────────────────
def build_authorize_url(config, redirect_uri):
    return (
        f'{AUTH_URL}?response_type=code'
        f'&client_id={config.client_id}'
        f'&redirect_uri={redirect_uri}'
    )


def exchange_code(config, code, redirect_uri):
    """Troca o 'code' do callback por access/refresh token."""
    resp = requests.post(TOKEN_URL, data={
        'grant_type': 'authorization_code',
        'client_id': config.client_id,
        'client_secret': config.client_secret,
        'code': code,
        'redirect_uri': redirect_uri,
    }, headers={'Accept': 'application/json'}, timeout=TIMEOUT)
    _store_token(config, _json(resp))


def refresh_token(config):
    resp = requests.post(TOKEN_URL, data={
        'grant_type': 'refresh_token',
        'client_id': config.client_id,
        'client_secret': config.client_secret,
        'refresh_token': config.refresh_token,
    }, headers={'Accept': 'application/json'}, timeout=TIMEOUT)
    _store_token(config, _json(resp))


def _store_token(config, data):
    if 'access_token' not in data:
        raise MLError(f'Resposta OAuth sem token: {data}')
    config.access_token = data['access_token']
    if data.get('refresh_token'):
        config.refresh_token = data['refresh_token']
    if data.get('user_id'):
        config.seller_id = str(data['user_id'])
    config.token_expira_em = timezone.now() + timedelta(seconds=int(data.get('expires_in', 21600)))
    config.save()


def _valid_access_token(config):
    """Renova o token se estiver expirado ou perto de expirar."""
    margem = timezone.now() + timedelta(minutes=5)
    if not config.access_token or not config.token_expira_em or config.token_expira_em <= margem:
        if not config.refresh_token:
            raise MLError('Não conectado ao Mercado Livre. Autorize o app primeiro.')
        refresh_token(config)
    return config.access_token


# ── Chamadas à API ───────────────────────────────────────────────────────
def _json(resp):
    try:
        data = resp.json()
    except ValueError:
        raise MLError(f'HTTP {resp.status_code}: resposta não-JSON')
    if resp.status_code >= 400:
        raise MLError(f'HTTP {resp.status_code}: {data}')
    return data


def _api_get(config, path, params=None):
    token = _valid_access_token(config)
    resp = requests.get(f'{API}{path}', params=params or {},
                        headers={'Authorization': f'Bearer {token}'}, timeout=TIMEOUT)
    if resp.status_code == 401:  # token expirou no meio — renova 1x e tenta de novo
        refresh_token(config)
        resp = requests.get(f'{API}{path}', params=params or {},
                            headers={'Authorization': f'Bearer {config.access_token}'}, timeout=TIMEOUT)
    return _json(resp)


def iter_item_ids(config):
    """IDs dos anúncios ATIVOS do vendedor (paginado). O filtro status=active
    garante que pausados/finalizados/removidos não sejam capturados — eles são
    despublicados pela lógica de sincronização."""
    offset, limit = 0, 50
    while True:
        data = _api_get(config, f'/users/{config.seller_id}/items/search',
                        {'limit': limit, 'offset': offset, 'status': 'active'})
        results = data.get('results', [])
        for item_id in results:
            yield item_id
        total = data.get('paging', {}).get('total', 0)
        offset += limit
        if offset >= total or not results:
            break


def fetch_item(config, item_id):
    return _api_get(config, f'/items/{item_id}')


def fetch_description(config, item_id):
    try:
        data = _api_get(config, f'/items/{item_id}/description')
        return (data.get('plain_text') or data.get('text') or '').strip()
    except MLError:
        return ''


# ── Mapeamento de atributos ML → model Carro ─────────────────────────────
def _attrs(item):
    """Transforma a lista de atributos do ML num dict {ID: value_name}."""
    out = {}
    for a in item.get('attributes', []):
        val = a.get('value_name')
        if val is None and a.get('values'):
            val = a['values'][0].get('name')
        out[a.get('id')] = val
    return out


def _norm(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return s.lower().strip()


def _to_int(s):
    if not s:
        return 0
    digits = re.sub(r'[^\d]', '', str(s))
    return int(digits) if digits else 0


def _map_cambio(valor):
    v = _norm(valor)
    if 'cvt' in v:
        return Carro.Cambio.CVT
    if 'automatiz' in v:
        return Carro.Cambio.AUTOMATIZADO
    if 'autom' in v:
        return Carro.Cambio.AUTOMATICO
    return Carro.Cambio.MANUAL


def _map_combustivel(valor):
    v = _norm(valor)
    if 'diesel' in v:
        return Carro.Combustivel.DIESEL
    if 'eletr' in v:
        return Carro.Combustivel.ELETRICO
    if 'hibr' in v:
        return Carro.Combustivel.HIBRIDO
    if 'gnv' in v or 'gnc' in v:
        return Carro.Combustivel.GNV
    if 'flex' in v or ('alcool' in v and 'gasolina' in v) or 'e alcool' in v:
        return Carro.Combustivel.FLEX
    if 'alcool' in v or 'etanol' in v:
        return Carro.Combustivel.ETANOL
    if 'gasolina' in v:
        return Carro.Combustivel.GASOLINA
    return Carro.Combustivel.FLEX


# ── Sincronização ────────────────────────────────────────────────────────
def _upsert_carro(config, item, descricao):
    attrs = _attrs(item)
    ml_id = item['id']
    carro = Carro.objects.filter(ml_id=ml_id).first() or Carro(ml_id=ml_id)
    novo = carro.pk is None

    marca = attrs.get('BRAND') or ''
    modelo = attrs.get('MODEL') or ''
    versao = attrs.get('TRIM') or ''
    # fallback: se o ML não trouxe marca/modelo, usa o título
    if not marca and not modelo:
        modelo = item.get('title', '')[:120]

    ano_modelo = _to_int(attrs.get('VEHICLE_YEAR')) or timezone.now().year
    ano_fab = _to_int(attrs.get('MANUFACTURING_YEAR')) or ano_modelo

    carro.marca = marca[:60]
    carro.modelo = modelo[:120]
    carro.versao = versao[:120]
    carro.ano_modelo = ano_modelo
    carro.ano_fabricacao = ano_fab
    carro.km = _to_int(attrs.get('KILOMETERS'))
    carro.preco = item.get('price') or 0
    carro.cambio = _map_cambio(attrs.get('TRANSMISSION'))
    carro.combustivel = _map_combustivel(attrs.get('FUEL_TYPE'))
    carro.cor = (attrs.get('COLOR') or attrs.get('VEHICLE_COLOR') or '')[:40]
    carro.portas = _to_int(attrs.get('DOORS')) or carro.portas or 4
    if descricao:
        carro.descricao = descricao
    carro.ml_permalink = item.get('permalink', '')

    status = item.get('status')  # active | paused | closed
    carro.ativo = (status == 'active') and config.importar_como_ativo
    carro.vendido = status == 'closed'

    if novo and not carro.slug:
        base = slugify(f'{carro.marca}-{carro.modelo}-{carro.versao}-{carro.ano_modelo}') or slugify(ml_id)
        slug = base
        i = 2
        while Carro.objects.filter(slug=slug).exists():
            slug = f'{base}-{i}'
            i += 1
        carro.slug = slug

    carro.save()
    fotos = _sync_fotos(carro, item)
    return novo, fotos


def _sync_fotos(carro, item):
    """Baixa fotos novas do anúncio e salva (vai para o Cloudinary em produção)."""
    existentes = set(carro.fotos.values_list('ml_pic_id', flat=True))
    novas = 0
    for ordem, pic in enumerate(item.get('pictures', [])):
        pid = pic.get('id')
        if not pid or pid in existentes:
            continue
        url = pic.get('secure_url') or pic.get('url')
        if not url:
            continue
        try:
            r = requests.get(url, timeout=TIMEOUT)
            if r.status_code != 200:
                continue
            FotoCarro.objects.create(
                carro=carro, ml_pic_id=pid, ordem=ordem,
                imagem=ContentFile(r.content, name=f'{item["id"]}_{pid}.jpg'),
            )
            novas += 1
        except requests.RequestException:
            continue
    return novas


def sync(config):
    """Importa todos os anúncios do vendedor. Retorna um resumo."""
    if not config.conectado:
        raise MLError('Não conectado ao Mercado Livre. Autorize o app primeiro.')

    criados = atualizados = fotos_total = 0
    vistos = []
    for item_id in iter_item_ids(config):
        item = fetch_item(config, item_id)
        descricao = fetch_description(config, item_id)
        novo, fotos = _upsert_carro(config, item, descricao)
        criados += 1 if novo else 0
        atualizados += 0 if novo else 1
        fotos_total += fotos
        vistos.append(item_id)

    # Despublica carros vindos do ML que não apareceram mais nesta sincronização
    # (anúncio removido/excluído no Mercado Livre). Só executa se o loop terminou
    # sem erro — assim um erro de API no meio não esconde o estoque por engano.
    # Não apaga: deixa ativo=False para você revisar/reativar/excluir no admin.
    despublicados = (
        Carro.objects
        .exclude(ml_id='')
        .exclude(ml_id__in=vistos)
        .filter(ativo=True)
        .update(ativo=False)
    )

    resumo = (f'{len(vistos)} anúncios ativos capturados '
              f'({criados} novos, {atualizados} atualizados) · '
              f'{despublicados} despublicados · {fotos_total} fotos')
    config.ultima_sincronizacao = timezone.now()
    config.ultimo_resultado = resumo
    config.save()
    return {'ativos': len(vistos), 'criados': criados, 'atualizados': atualizados,
            'fotos': fotos_total, 'despublicados': despublicados,
            'total_anuncios': len(vistos), 'resumo': resumo}


def contar_despublicados():
    """Quantos carros vindos do ML estão despublicados (candidatos à limpeza)."""
    return Carro.objects.exclude(ml_id='').filter(ativo=False).count()


def limpar_despublicados():
    """Remove permanentemente os carros vindos do ML que estão despublicados
    (ml_id preenchido e ativo=False) — limpa duplicados de anúncios relistados
    e anúncios já removidos. Apaga também as fotos (cascata). Nunca toca em
    carros manuais (ml_id vazio) nem nos publicados. Retorna a quantidade."""
    qs = Carro.objects.exclude(ml_id='').filter(ativo=False)
    n = qs.count()
    qs.delete()
    return n
