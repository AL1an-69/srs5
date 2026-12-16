import json
from datetime import date
from uuid import uuid4

from django.core.paginator import Paginator
from django.db.models import Count, Exists, OuterRef, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .models import Invoice, Market, SavedInvoice


def owner_id(request):
    if 'retail_owner' not in request.session:
        request.session['retail_owner'] = str(uuid4())
    return request.session['retail_owner']


@require_GET
def overview(request):
    by_month = Invoice.objects.dates('date', 'month')
    monthly = [
        {'month': month, **Invoice.objects.filter(date__year=month.year, date__month=month.month)
         .aggregate(total=Sum('total'), orders=Count('id'))}
        for month in by_month
    ]
    maximum = max((item['total'] for item in monthly), default=0)
    for item in monthly:
        item['width'] = int(100 * item['total'] / maximum) if maximum else 0
    return render(request, 'retail/overview.html', {
        'stats': Invoice.objects.aggregate(total=Sum('total'), orders=Count('id'),
                                           markets=Count('market', distinct=True)),
        'monthly': monthly,
    })


@require_GET
@never_cache
def invoices(request, saved_only=False):
    owner = owner_id(request)
    invoices = Invoice.objects.select_related('market').annotate(
        is_saved=Exists(SavedInvoice.objects.filter(owner=owner, invoice=OuterRef('pk')))
    )
    month = request.GET.get('month', '')
    market = request.GET.get('market', '')
    if saved_only:
        invoices = invoices.filter(is_saved=True)
        month = market = ''
    else:
        if month:
            try:
                first = date.fromisoformat(month + '-01')
            except ValueError:
                return JsonResponse({'error': 'Некорректный период.'}, status=400)
            invoices = invoices.filter(date__month=first.month, date__year=first.year)
        if market:
            if not market.isascii() or not market.isdigit() or len(market) > 10:
                return JsonResponse({'error': 'Некорректная страна.'}, status=400)
            invoices = invoices.filter(market_id=market)
    page = Paginator(invoices, 12).get_page(request.GET.get('page'))
    context = {
        'page_obj': page, 'saved_only': saved_only, 'month': month, 'market': market,
        'list_url': reverse('saved' if saved_only else 'invoices'),
    }
    if request.GET.get('fragment') == '1':
        return render(request, 'retail/partials/results.html', context)
    context.update(months=Invoice.objects.dates('date', 'month'), markets=Market.objects.order_by('name'))
    return render(request, 'retail/invoices.html', context)


@require_GET
@never_cache
def invoice_detail(request, pk):
    invoice = get_object_or_404(Invoice.objects.select_related('market'), pk=pk)
    return JsonResponse({
        'number': invoice.number, 'date': invoice.date.isoformat(),
        'market': invoice.market.name, 'total': str(invoice.total),
        'lines': invoice.line_count, 'units': invoice.units,
    })


@require_POST
@never_cache
def save_invoice(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    try:
        payload = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Некорректный JSON.'}, status=400)
    if not isinstance(payload, dict) or type(payload.get('saved')) is not bool:
        return JsonResponse({'error': 'Укажите состояние закладки.'}, status=400)
    filters = {'owner': owner_id(request), 'invoice': invoice}
    if payload['saved']:
        SavedInvoice.objects.get_or_create(**filters)
    else:
        SavedInvoice.objects.filter(**filters).delete()
    return JsonResponse({'saved': payload['saved']})
