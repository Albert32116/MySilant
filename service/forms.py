from django import forms
from .models import Machine, Maintenance, Complaint, Directory
from .access import machines, MANAGER, role

class RecordForm(forms.ModelForm):
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        for name, field in self.fields.items():
            if isinstance(field, forms.DateField):
                field.widget = forms.DateInput(format='%Y-%m-%d', attrs={'type':'date'})
            if name in ('client','service_company'):
                field.label_from_instance = lambda u: u.first_name or u.username
        if 'machine' in self.fields:
            self.fields['machine'].queryset = machines(user)
        if self.instance.pk and 'machine' in self.fields and role(user) != MANAGER:
            self.fields['machine'].disabled = True

class MachineForm(RecordForm):
    class Meta:
        model = Machine
        fields = '__all__'
class MaintenanceForm(RecordForm):
    class Meta:
        model = Maintenance
        exclude = ('service_company',)
class ComplaintForm(RecordForm):
    class Meta:
        model = Complaint
        exclude = ('service_company','downtime')
class DirectoryForm(RecordForm):
    class Meta:
        model = Directory
        fields = '__all__'
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['entity'].disabled = True
