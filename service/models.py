from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError


class Directory(models.Model):
    entity = models.CharField("Название сущности", max_length=32, choices=[('equipment', 'Модель техники'), ('engine', 'Модель двигателя'), ('transmission', 'Модель трансмиссии'), ('drive_axle', 'Модель ведущего моста'), ('steering_axle', 'Модель управляемого моста'), ('maintenance', 'Вид ТО'), ('organization', 'Организация, проводившая ТО'), ('failure', 'Узел отказа'), ('recovery', 'Способ восстановления')])
    name = models.CharField('Название', max_length=255)
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Справочник'
        verbose_name_plural = 'Справочники'
        ordering = ['entity', "pk"]
        constraints = [models.UniqueConstraint(fields=["entity", "name"], name="unique_directory_entry")]

    def __str__(self):
        return str(self.name)

class Machine(models.Model):
    serial_number = models.CharField('Зав. № машины', max_length=255, unique=True)
    equipment_model = models.ForeignKey("Directory", verbose_name='Модель техники', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'equipment'})
    engine_model = models.ForeignKey("Directory", verbose_name='Модель двигателя', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'engine'})
    engine_number = models.CharField('Зав. № двигателя', max_length=255)
    transmission_model = models.ForeignKey("Directory", verbose_name='Модель трансмиссии', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'transmission'})
    transmission_number = models.CharField('Зав. № трансмиссии', max_length=255)
    drive_axle_model = models.ForeignKey("Directory", verbose_name='Модель ведущего моста', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'drive_axle'})
    drive_axle_number = models.CharField('Зав. № ведущего моста', max_length=255)
    steering_axle_model = models.ForeignKey("Directory", verbose_name='Модель управляемого моста', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'steering_axle'})
    steering_axle_number = models.CharField('Зав. № управляемого моста', max_length=255)
    supply_contract = models.CharField('Договор поставки №, дата', max_length=255, blank=True)
    shipment_date = models.DateField('Дата отгрузки с завода')
    consignee = models.CharField('Грузополучатель (конечный потребитель)', max_length=255)
    delivery_address = models.TextField('Адрес поставки (эксплуатации)')
    equipment_options = models.TextField('Комплектация (доп. опции)', blank=True)
    client = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='Клиент', on_delete=models.PROTECT, related_name="+", limit_choices_to={"groups__name": 'Клиент'})
    service_company = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='Сервисная компания', on_delete=models.PROTECT, related_name="+", limit_choices_to={"groups__name": 'Сервисная организация'})

    class Meta:
        verbose_name = 'Машина'
        verbose_name_plural = 'Машины'
        ordering = ['-shipment_date', "pk"]

    def __str__(self):
        return str(self.serial_number)

class Maintenance(models.Model):
    maintenance_type = models.ForeignKey("Directory", verbose_name='Вид ТО', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'maintenance'})
    maintenance_date = models.DateField('Дата проведения ТО')
    operating_hours = models.PositiveIntegerField("Наработка, м/час")
    order_number = models.CharField('№ заказ-наряда', max_length=255)
    order_date = models.DateField('Дата заказ-наряда')
    organization = models.ForeignKey("Directory", verbose_name='Организация, проводившая ТО', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'organization'})
    machine = models.ForeignKey("Machine", verbose_name="Машина", on_delete=models.PROTECT, related_name="+")
    service_company = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='Сервисная компания', on_delete=models.PROTECT, related_name="+", limit_choices_to={"groups__name": 'Сервисная организация'})

    class Meta:
        verbose_name = 'ТО'
        verbose_name_plural = 'ТО'
        ordering = ['-maintenance_date', "pk"]

    def __str__(self):
        return str(self.order_number)

class Complaint(models.Model):
    failure_date = models.DateField('Дата отказа')
    operating_hours = models.PositiveIntegerField("Наработка, м/час")
    failure_node = models.ForeignKey("Directory", verbose_name='Узел отказа', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'failure'})
    failure_description = models.TextField('Описание отказа')
    recovery_method = models.ForeignKey("Directory", verbose_name='Способ восстановления', on_delete=models.PROTECT, related_name="+", limit_choices_to={"entity": 'recovery'})
    spare_parts = models.TextField('Используемые запасные части', blank=True)
    recovery_date = models.DateField('Дата восстановления', null=True, blank=True)
    downtime = models.PositiveIntegerField("Время простоя техники, дней", null=True, blank=True, editable=False)
    machine = models.ForeignKey("Machine", verbose_name="Машина", on_delete=models.PROTECT, related_name="+")
    service_company = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='Сервисная компания', on_delete=models.PROTECT, related_name="+", limit_choices_to={"groups__name": 'Сервисная организация'})

    class Meta:
        verbose_name = 'Рекламация'
        verbose_name_plural = 'Рекламации'
        ordering = ['-failure_date', "pk"]

    def __str__(self):
        return str(self.machine)

    def clean(self):
        super().clean()
        if self.failure_date and self.recovery_date and self.recovery_date < self.failure_date:
            raise ValidationError({'recovery_date': 'Дата восстановления не может быть раньше даты отказа.'})

    def save(self, *args, **kwargs):
        if self.recovery_date and self.failure_date:
            self.downtime = (self.recovery_date - self.failure_date).days
        else:
            self.downtime = None
        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields']) | {'downtime'}
        super().save(*args, **kwargs)
