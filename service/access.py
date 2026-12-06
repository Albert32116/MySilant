from .models import Machine, Maintenance, Complaint, Directory
CLIENT = 'Клиент'
SERVICE = 'Сервисная организация'
MANAGER = 'Менеджер'
ROLE_NAMES = [CLIENT, SERVICE, MANAGER]

def role(user):
    if not user.is_authenticated:
        return 'Гость'
    names = set(user.groups.values_list('name', flat=True))
    if user.is_superuser or MANAGER in names:
        return MANAGER
    if SERVICE in names:
        return SERVICE
    if CLIENT in names:
        return CLIENT
    return 'Без роли'

def machines(user):
    qs = Machine.objects.select_related('equipment_model','engine_model','transmission_model','drive_axle_model','steering_axle_model','client','service_company')
    r = role(user)
    if r == MANAGER:
        return qs
    if r == CLIENT:
        return qs.filter(client=user)
    if r == SERVICE:
        return qs.filter(service_company=user)
    return qs.none()

def records(user, model):
    if model is Machine:
        return machines(user)
    if model is Directory:
        return Directory.objects.all() if role(user) == MANAGER else Directory.objects.none()
    related = [f.name for f in model._meta.fields if f.many_to_one]
    return model.objects.select_related(*related).filter(machine__in=machines(user))

def can_write(user, model):
    r = role(user)
    return r == MANAGER or (model is Maintenance and r in (CLIENT, SERVICE)) or (model is Complaint and r == SERVICE)

def display_user(user):
    return user.first_name or user.username
