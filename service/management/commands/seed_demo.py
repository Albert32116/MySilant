import json
from pathlib import Path
from datetime import date
from django.conf import settings
from django.contrib.auth.models import Group, Permission, User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from service.models import Directory, Machine, Maintenance, Complaint
from service.access import CLIENT, SERVICE, MANAGER

class Command(BaseCommand):
    help = 'Импортирует учебные данные и создаёт демонстрационные учётные записи.'

    def add_arguments(self, parser):
        parser.add_argument('--password', required=True, help='Пароль новых демонстрационных пользователей (только для локальной проверки)')

    @transaction.atomic
    def handle(self, *args, **opts):
        password = opts['password']
        if len(password) < 10:
            raise CommandError('Пароль должен содержать не менее 10 символов.')
        data = json.loads((settings.BASE_DIR / 'data/source.json').read_text(encoding='utf-8'))
        groups = {}
        for name in (CLIENT, SERVICE, MANAGER):
            group, _ = Group.objects.get_or_create(name=name)
            allowed = {'machine': ['view'], 'maintenance': ['view','add','change'], 'complaint': ['view']}
            if name in (SERVICE, MANAGER): allowed['complaint'] += ['add','change']
            if name == MANAGER:
                allowed['machine'] += ['add','change']
                allowed['directory'] = ['view','add','change']
            codes = [f'{action}_{model}' for model, actions in allowed.items() for action in actions]
            group.permissions.set(Permission.objects.filter(content_type__app_label='service', codename__in=codes))
            groups[name] = group
        def account(login, name, group, staff=False):
            u, created = User.objects.get_or_create(username=login, defaults={'first_name': name,'is_staff': staff,'is_superuser': staff})
            if created:
                u.set_password(password); u.save()
            u.groups.add(groups[group])
            return u
        clients = {name: account(f'client{i}',name,CLIENT) for i,name in enumerate(sorted({r[12] for r in data['machines']}),1)}
        services = {name: account(f'service{i}',name,SERVICE) for i,name in enumerate(sorted({r[16] for r in data['machines']}),1)}
        account('manager','Менеджер ЧЗСА',MANAGER)
        account('admin','Администратор',MANAGER,True)
        def directory(entity, name):
            return Directory.objects.get_or_create(entity=entity,name=str(name).strip())[0]
        machines = {}
        for r in data['machines']:
            m, _ = Machine.objects.get_or_create(serial_number=str(r[2]).strip(), defaults={
                'equipment_model':directory('equipment',r[1]),'engine_model':directory('engine',r[3]),'engine_number':str(r[4]).strip(),
                'transmission_model':directory('transmission',r[5]),'transmission_number':str(r[6]).strip(),
                'drive_axle_model':directory('drive_axle',r[7]),'drive_axle_number':str(r[8]).strip(),
                'steering_axle_model':directory('steering_axle',r[9]),'steering_axle_number':str(r[10]).strip(),
                'shipment_date':date.fromisoformat(r[11]),'client':clients[r[12]],'consignee':r[13], 'delivery_address':r[14],
                'equipment_options':r[15] or '', 'service_company':services[r[16]], 'supply_contract':''})
            machines[m.serial_number] = m
        for r in data['maintenance']:
            m = machines[str(r[0]).strip()]
            Maintenance.objects.get_or_create(machine=m, order_number=r[4], defaults={
                'maintenance_type':directory('maintenance',r[1]),'maintenance_date':date.fromisoformat(r[2]),'operating_hours':r[3],
                'order_date':date.fromisoformat(r[5]),'organization':directory('organization',r[6]),'service_company':m.service_company})
        for r in data['complaints']:
            m = machines[str(r[0]).strip()]
            Complaint.objects.get_or_create(machine=m, failure_date=date.fromisoformat(r[1]), operating_hours=r[2], defaults={
                'failure_node':directory('failure',r[3]),'failure_description':r[4],'recovery_method':directory('recovery',r[5]),
                'spare_parts':r[6] or '', 'recovery_date':date.fromisoformat(r[7]) if r[7] else None,'service_company':m.service_company})
        self.stdout.write(self.style.SUCCESS(f'Машины: {Machine.objects.count()}, ТО: {Maintenance.objects.count()}, рекламации: {Complaint.objects.count()}'))
        for name, u in {**clients, **services}.items(): self.stdout.write(f'{u.username}: {name}')
        self.stdout.write('Менеджер: manager; администратор: admin. Пароль новых аккаунтов задан при вызове команды.')
