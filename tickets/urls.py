from django.urls import path

from . import views

urlpatterns = [
    path("clients/", views.clients),
    path("clients/<int:pk>/", views.client_detail),
    path("clients/<int:pk>/contracts/", views.client_contracts),
    path("clients/<int:pk>/systems/", views.client_systems),
    path("contracts/<int:pk>/", views.contract_delete),
    path("systems/", views.my_systems),
    path("technicians/", views.technicians),
    path("dashboard/", views.dashboard),
    path("tickets/", views.ticket_list),
    path("tickets/check/", views.check),
    path("tickets/<int:pk>/", views.ticket_detail),
    path("tickets/<int:pk>/assign/", views.assign),
    path("tickets/<int:pk>/priority/", views.priority),
    path("tickets/<int:pk>/start/", views.start),
    path("tickets/<int:pk>/visit/", views.visit),
    path("tickets/<int:pk>/confirm/", views.confirm),
    path("tickets/<int:pk>/close/", views.close),
    path("tickets/<int:pk>/hold/", views.hold),
    path("tickets/<int:pk>/cancel/", views.cancel),
    path("tickets/<int:pk>/reopen/", views.reopen),
]
