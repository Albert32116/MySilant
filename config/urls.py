from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include,path
from django.views.generic import TemplateView
from service import views, api
urlpatterns = [
    path('',views.home,name='home'),
    path('admin/',admin.site.urls),
    path('accounts/login/',LoginView.as_view(template_name='registration/login.html'),name='login'),
    path('accounts/logout/',LogoutView.as_view(),name='logout'),
    path('accounts/signup/',views.signup_closed,name='account_signup'),
    path('public/<str:serial>/',views.public_detail,name='public_detail'),
    path('api/public/search/',api.public_search,name='api-public'),
    path('api/docs/',TemplateView.as_view(template_name='service/api_docs.html'),name='api-docs'),
    path('api/',include(api.router.urls)),
    path('<str:section>/',views.listing,name='listing'),
    path('<str:section>/new/',views.edit,name='create'),
    path('<str:section>/<int:pk>/',views.detail,name='detail'),
    path('<str:section>/<int:pk>/edit/',views.edit,name='edit'),
]
