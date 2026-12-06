from django.contrib import admin
from .models import Machine, Maintenance, Complaint, Directory
@admin.register(Directory)
class DirectoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'entity')
    list_filter = ('entity',)
    search_fields = ('name','description')
@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = ('serial_number','equipment_model','shipment_date','client','service_company')
    search_fields = ('serial_number','client__first_name','service_company__first_name')
    list_filter = ('equipment_model','shipment_date','service_company')
@admin.register(Maintenance)
class MaintenanceAdmin(admin.ModelAdmin):
    list_display = ('machine','maintenance_type','maintenance_date','operating_hours')
    list_filter = ('maintenance_type','service_company')
@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('machine','failure_node','failure_date','recovery_date','downtime')
    list_filter = ('failure_node','service_company')
    readonly_fields = ('downtime',)
