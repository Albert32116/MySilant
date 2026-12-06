from .models import Machine, Maintenance, Complaint, Directory
CATALOG = {
    'machines': (Machine, 'Общая информация', 'Информация о комплектации и технических характеристиках Вашей техники',
        ['equipment_model','engine_model','transmission_model','steering_axle_model','drive_axle_model']),
    'maintenance': (Maintenance, 'ТО', 'Информация о проведённых ТО Вашей техники', ['maintenance_type','machine','service_company']),
    'complaints': (Complaint, 'Рекламации', 'Информация о рекламациях Вашей техники', ['failure_node','recovery_method','service_company']),
    'directories': (Directory, 'Справочники', 'Справочная информация', ['entity']),
}
PUBLIC_FIELDS = [f.name for f in Machine._meta.fields if f.name != 'id'][:10]

def fields_for(model):
    return [f.name for f in model._meta.fields if f.name != 'id']

def filtered(qs, query, filter_names):
    for name in filter_names:
        value = query.get(name, '')
        if value:
            if name == 'machine': qs = qs.filter(machine__serial_number=value)
            elif name == 'entity': qs = qs.filter(entity=value)
            elif str(value).isdigit(): qs = qs.filter(**{name+'_id':int(value)})
            else: qs = qs.none()
    sort = query.get('ordering', '')
    if sort.lstrip('-') in fields_for(qs.model):
        field = qs.model._meta.get_field(sort.lstrip('-'))
        key = field.name
        if field.many_to_one:
            key += '__serial_number' if field.related_model is Machine else ('__name' if field.related_model is Directory else '__first_name')
        qs = qs.order_by(('-' if sort.startswith('-') else '') + key, 'pk')
    return qs
