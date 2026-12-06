from rest_framework import serializers, viewsets, permissions, routers
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from .models import Machine, Maintenance, Complaint, Directory
from .access import records, display_user
from .catalog import PUBLIC_FIELDS, fields_for, filtered, CATALOG

class DirectorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Directory
        fields = ('id','entity','name','description')
class DisplayUser(serializers.Field):
    def to_representation(self, value): return display_user(value)

def make_serializer(model, fields, public=False):
    attrs={}
    for name in fields:
        field=model._meta.get_field(name)
        if field.many_to_one:
            if field.related_model is Directory: attrs[name]=DirectorySerializer(read_only=True)
            elif field.related_model is Machine: attrs[name]=serializers.SlugRelatedField(slug_field='serial_number',read_only=True)
            else: attrs[name]=DisplayUser(read_only=True)
    attrs['Meta']=type('Meta',(),{'model':model,'fields':tuple(fields) if public else ('id',*fields)})
    return type(model.__name__+('Public' if public else '')+'Serializer',(serializers.ModelSerializer,),attrs)
MachineSerializer=make_serializer(Machine,fields_for(Machine))
MaintenanceSerializer=make_serializer(Maintenance,fields_for(Maintenance))
ComplaintSerializer=make_serializer(Complaint,fields_for(Complaint))
# Public responses must expose exactly ten fields, directory names only.
class PublicMachineSerializer(serializers.ModelSerializer):
    equipment_model=serializers.StringRelatedField()
    engine_model=serializers.StringRelatedField()
    transmission_model=serializers.StringRelatedField()
    drive_axle_model=serializers.StringRelatedField()
    steering_axle_model=serializers.StringRelatedField()
    class Meta:
        model=Machine
        fields=PUBLIC_FIELDS

class ScopedReadOnly(viewsets.ReadOnlyModelViewSet):
    permission_classes=[permissions.IsAuthenticated]
    def get_queryset(self):
        qs=records(self.request.user,self.serializer_class.Meta.model)
        return filtered(qs,self.request.query_params,CATALOG[self.section][3])
class MachineViewSet(ScopedReadOnly):
    serializer_class=MachineSerializer
    section='machines'
class MaintenanceViewSet(ScopedReadOnly):
    serializer_class=MaintenanceSerializer
    section='maintenance'
class ComplaintViewSet(ScopedReadOnly):
    serializer_class=ComplaintSerializer
    section='complaints'
router=routers.DefaultRouter()
router.register('machines',MachineViewSet,basename='api-machines')
router.register('maintenance',MaintenanceViewSet,basename='api-maintenance')
router.register('complaints',ComplaintViewSet,basename='api-complaints')

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def public_search(request):
    serial=request.query_params.get('serial','').strip()
    if not serial: return Response({'detail':'Укажите заводской номер.'},status=400)
    obj=Machine.objects.filter(serial_number=serial).first()
    if not obj: return Response({'detail':'Данных о машине с таким заводским номером нет в системе.'},status=404)
    return Response(PublicMachineSerializer(obj).data)
