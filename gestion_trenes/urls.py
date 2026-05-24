from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('registro/', views.registro, name='registro'),
    path('panel/', views.panel_usuario, name='panel_usuario'),
    path('viaje/<int:viaje_id>/mapa/', views.mapa_rutas, name='mapa_rutas'),
    path('viaje/<int:viaje_id>/asientos/', views.seleccionar_asiento, name='seleccionar_asiento'),
    path('viaje/<int:viaje_id>/reservar/', views.crear_reserva, name='crear_reserva'),
    path('reserva/<str:codigo_reserva>/', views.detalle_reserva, name='detalle_reserva'),
    path('reserva/<str:codigo_reserva>/pagar/', views.pagar_reserva, name='pagar_reserva'),
    path('reserva/<str:codigo_reserva>/modificar/', views.modificar_reserva, name='modificar_reserva'),
    path('reserva/<str:codigo_reserva>/anular/', views.anular_reserva, name='anular_reserva'),
    path('reserva/<str:codigo_reserva>/imprimir/', views.imprimir_billete, name='imprimir_billete'),
    path('reserva/<str:codigo_reserva>/descargar_pdf/', views.descargar_billete_pdf, name='descargar_billete_pdf'),
    path('reserva/<str:codigo_reserva>/reclamar/', views.crear_reclamacion, name='crear_reclamacion'),
    path('reserva/<str:codigo_reserva>/subastar/', views.poner_en_subasta, name='poner_en_subasta'),
    path('reserva/<str:codigo_reserva>/comprar_subasta/', views.comprar_subasta, name='comprar_subasta'),
    path('reserva/<str:codigo_reserva>/reembolso_retraso/', views.solicitar_reembolso_retraso, name='solicitar_reembolso_retraso'),
    path('reserva/<str:codigo_reserva>/bistro/', views.realizar_pedido_cafeteria, name='realizar_pedido_cafeteria'),
    path('reserva/<str:codigo_reserva>/factura/', views.descargar_factura, name='descargar_factura'),
    path('reserva/<str:codigo_reserva>/diario/', views.publicar_mensaje_abordo, name='publicar_mensaje_abordo'),
    path('panel/exportar/', views.exportar_historial_excel, name='exportar_historial_excel'),
    path('verificar/billete/<str:codigo_reserva>/', views.verificar_billete, name='verificar_billete'),
    path('viaje/<int:viaje_id>/guardar_nota/', views.guardar_nota_mapa, name='guardar_nota_mapa'),
]
