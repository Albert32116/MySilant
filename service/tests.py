from django.test import TestCase
from django.core.management import call_command
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Machine, Maintenance, Complaint, Directory
from .catalog import PUBLIC_FIELDS

class ServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo',password='LocalTestPass123!')
        cls.machine=Machine.objects.get(serial_number='0017')
        cls.client_user=cls.machine.client
        cls.service_user=cls.machine.service_company
        cls.manager=User.objects.get(username='manager')
        cls.other=Machine.objects.exclude(client=cls.client_user).first()
    def test_import_counts(self):
        self.assertEqual(Machine.objects.count(),10)
        self.assertEqual(Maintenance.objects.count(),36)
        self.assertEqual(Complaint.objects.count(),12)
        self.assertEqual(Complaint.objects.get(machine=self.machine,operating_hours=123).downtime,7)
    def test_seed_idempotent(self):
        call_command('seed_demo',password='LocalTestPass123!')
        self.test_import_counts()
    def test_guest_search(self):
        response=self.client.get('/',{'serial':'0017'})
        self.assertContains(response,'0017')
        self.assertNotContains(response,self.machine.consignee)
        self.assertContains(self.client.get('/',{'serial':'0000'}),'нет в системе')
        self.assertEqual(self.client.get('/maintenance/').status_code,302)
    def test_guest_api(self):
        response=self.client.get('/api/public/search/',{'serial':'0017'})
        self.assertEqual(set(response.json()),set(PUBLIC_FIELDS))
        self.assertIn(self.client.get('/api/machines/').status_code,(401,403))
    def test_client_scope(self):
        self.client.force_login(self.client_user)
        response=self.client.get('/api/machines/')
        self.assertEqual({m['id'] for m in response.json()},set(Machine.objects.filter(client=self.client_user).values_list('id',flat=True)))
        self.assertEqual(self.client.get(f'/machines/{self.other.pk}/').status_code,404)
        self.assertEqual(self.client.get(f'/api/machines/{self.other.pk}/').status_code,404)
        self.assertEqual(self.client.get('/maintenance/new/').status_code,200)
        self.assertEqual(self.client.get('/complaints/new/').status_code,403)
        self.assertEqual(self.client.get('/machines/new/').status_code,403)
    def test_service_permissions(self):
        self.client.force_login(self.service_user)
        self.assertEqual(self.client.get('/complaints/new/').status_code,200)
        self.assertEqual(self.client.get('/machines/new/').status_code,403)
        self.assertEqual(self.client.get('/directories/').status_code,403)
    def test_manager_permissions_and_filters(self):
        self.client.force_login(self.manager)
        self.assertEqual(len(self.client.get('/api/machines/').json()),10)
        self.assertEqual(self.client.get('/machines/new/').status_code,200)
        self.assertEqual(self.client.get('/directories/').status_code,200)
        for path in ('/machines/','/maintenance/','/complaints/','/directories/'):
            self.assertEqual(self.client.get(path).status_code,200)
        rows=self.client.get('/api/maintenance/',{'machine':'0017'}).json()
        self.assertEqual(len(rows),3)
        self.assertTrue(all(r['machine']=='0017' for r in rows))
    def test_signup_closed(self):
        self.assertEqual(self.client.get('/accounts/signup/').status_code,403)
        self.assertEqual(self.client.post('/accounts/signup/',{'username':'new','password1':'Secret123!'}).status_code,403)
        self.assertFalse(User.objects.filter(username='new').exists())
    def test_forged_machine_on_create(self):
        self.client.force_login(self.client_user)
        old=Maintenance.objects.count()
        sample=Maintenance.objects.filter(machine=self.machine).first()
        response=self.client.post('/maintenance/new/',{'machine':self.other.pk,'maintenance_type':sample.maintenance_type_id,'maintenance_date':'2024-01-02','operating_hours':200,'order_number':'FORGED','order_date':'2024-01-01','organization':sample.organization_id})
        self.assertEqual(response.status_code,200)
        self.assertEqual(Maintenance.objects.count(),old)
