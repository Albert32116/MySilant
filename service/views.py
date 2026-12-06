from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.utils.http import urlencode
from django.contrib.auth import get_user_model
from .models import Machine, Maintenance, Complaint, Directory
from .access import role, records, can_write, MANAGER, display_user
from .catalog import CATALOG, PUBLIC_FIELDS, fields_for, filtered
from .forms import MachineForm, MaintenanceForm, ComplaintForm, DirectoryForm
FORMS = {Machine: MachineForm, Maintenance: MaintenanceForm, Complaint: ComplaintForm, Directory: DirectoryForm}

def catalog(section):
    if section not in CATALOG: raise Http404
    return CATALOG[section]

def columns(model, fields):
    return [(n, model._meta.get_field(n).verbose_name) for n in fields]

def value(obj, name):
    v = getattr(obj, name)
    if name in ('client','service_company'): return display_user(v)
    if name == 'entity': return obj.get_entity_display()
    return v if v is not None and v != '' else '—'

def table(qs, fields, section, public=False):
    return [{'cells':[value(obj,n) for n in fields], 'url':reverse('public_detail',args=[obj.serial_number]) if public else reverse('detail',args=[section,obj.pk])} for obj in qs]

def home(request):
    if request.user.is_authenticated: return redirect('listing',section='machines')
    serial = request.GET.get('serial','').strip()
    rows = Machine.objects.filter(serial_number=serial).select_related('equipment_model','engine_model','transmission_model','drive_axle_model','steering_axle_model') if serial else Machine.objects.none()
    return render(request,'service/home.html', {'serial':serial,'searched':'serial' in request.GET,
        'columns':columns(Machine,PUBLIC_FIELDS),'rows':table(rows,PUBLIC_FIELDS,'machines',True)})

def public_detail(request, serial):
    obj = get_object_or_404(Machine,serial_number=serial)
    return render(request,'service/detail.html', {'title':f'Машина {obj.serial_number}','items':detail_items(obj,PUBLIC_FIELDS),'public':True})

def detail_items(obj, fields):
    items = []
    for n,label in columns(type(obj),fields):
        raw = getattr(obj,n)
        items.append({'label':label,'value':value(obj,n),'description':(raw.description or 'Описание не предоставлено в исходных данных.') if isinstance(raw,Directory) else ''})
    return items

def nav(user):
    return [(k,v[1]) for k,v in CATALOG.items() if k != 'directories' or role(user)==MANAGER]

def filter_options(qs, names, query):
    result=[]
    for n in names:
        f=qs.model._meta.get_field(n)
        if n=='entity': choices=list(f.choices)
        elif n=='machine': choices=[(x,x) for x in qs.order_by('machine__serial_number').values_list('machine__serial_number',flat=True).distinct()]
        else:
            ids=qs.order_by().values_list(n+'_id',flat=True).distinct()
            opts=f.related_model.objects.filter(pk__in=ids)
            choices=[(str(o.pk),display_user(o) if n=='service_company' else str(o)) for o in opts]
        result.append({'name':n,'label':f.verbose_name,'choices':choices,'selected':query.get(n,'')})
    return result

@login_required
def listing(request,section):
    model,title,subtitle,filter_names=catalog(section)
    if model is Directory and role(request.user)!=MANAGER: raise PermissionDenied
    base=records(request.user,model)
    qs=filtered(base,request.GET,filter_names)
    fields=fields_for(model)
    sort=request.GET.get('ordering','')
    headers=[]
    for n,label in columns(model,fields):
        params=request.GET.copy(); params['ordering']=('-'+n if sort==n else n)
        headers.append({'name':n,'label':label,'url':'?'+params.urlencode(),'active':sort.lstrip('-')==n,'descending':sort.startswith('-')})
    return render(request,'service/list.html', {'section':section,'title':title,'subtitle':subtitle,'nav':nav(request.user),
        'role':role(request.user),'organization':display_user(request.user),'headers':headers,'rows':table(qs,fields,section),
        'filters':filter_options(base,filter_names,request.GET),'ordering':sort,'can_write':can_write(request.user,model),'count':qs.count()})

@login_required
def detail(request,section,pk):
    model,title,_,_=catalog(section)
    obj=get_object_or_404(records(request.user,model),pk=pk)
    return render(request,'service/detail.html', {'section':section,'title':f'{title} · {obj}', 'items':detail_items(obj,fields_for(model)),
        'object':obj,'can_write':can_write(request.user,model),'nav':nav(request.user)})

@login_required
def edit(request,section,pk=None):
    model,title,_,_=catalog(section)
    if not can_write(request.user,model): raise PermissionDenied
    obj=get_object_or_404(records(request.user,model),pk=pk) if pk is not None else None
    form=FORMS[model](request.POST if request.method=='POST' else None,instance=obj,user=request.user)
    if request.method=='POST' and form.is_valid():
        instance=form.save(commit=False)
        if model in (Maintenance,Complaint): instance.service_company=instance.machine.service_company
        instance.save()
        messages.success(request,'Данные сохранены.')
        return redirect('detail',section=section,pk=instance.pk)
    return render(request,'service/form.html',{'form':form,'title':('Изменение' if obj else 'Добавление')+' · '+title,'section':section})


def signup_closed(request):
    from allauth.account.adapter import get_adapter
    if not get_adapter(request).is_open_for_signup(request):
        return render(request, 'account/signup_closed.html', status=403)
    raise PermissionDenied
