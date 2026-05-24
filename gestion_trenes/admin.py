from django.contrib import admin
from .models import Tren, Asiento, Ruta, Viaje, Billete, Reclamacion, PedidoCafeteria, MensajeAboard, NotaMapa

class AsientoInline(admin.TabularInline):
    model = Asiento
    extra = 0

@admin.register(Tren)
class TrenAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'modelo', 'activo', 'total_asientos')
    list_filter = ('modelo', 'activo')
    search_fields = ('nombre',)
    inlines = [AsientoInline]

    def total_asientos(self, obj):
        return obj.asientos.count()
    total_asientos.short_description = 'Asientos'

@admin.register(Asiento)
class AsientoAdmin(admin.ModelAdmin):
    list_display = ('tren', 'coche', 'numero', 'clase', 'posicion')
    list_filter = ('tren', 'clase', 'posicion')
    search_fields = ('numero',)

@admin.register(Ruta)
class RutaAdmin(admin.ModelAdmin):
    list_display = ('origen', 'destino', 'precio_base')
    search_fields = ('origen', 'destino')

@admin.register(Viaje)
class ViajeAdmin(admin.ModelAdmin):
    list_display = ('id', 'ruta', 'tren', 'hora_salida', 'hora_llegada', 'precio_especifico')
    list_filter = ('hora_salida', 'ruta__origen', 'ruta__destino')
    date_hierarchy = 'hora_salida'

@admin.register(Billete)
class BilleteAdmin(admin.ModelAdmin):
    list_display = ('codigo_reserva', 'usuario', 'viaje', 'asiento', 'estado', 'fecha_reserva')
    list_filter = ('estado', 'fecha_reserva')
    search_fields = ('codigo_reserva', 'usuario__username', 'usuario__email')
    readonly_fields = ('codigo_reserva', 'fecha_reserva')

@admin.register(Reclamacion)
class ReclamacionAdmin(admin.ModelAdmin):
    list_display = ('id', 'billete', 'usuario', 'estado', 'fecha_creacion')
    list_filter = ('estado', 'fecha_creacion')
    search_fields = ('billete__codigo_reserva', 'usuario__username', 'asunto')

@admin.register(PedidoCafeteria)
class PedidoCafeteriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'billete', 'items', 'estado', 'fecha_pedido')
    list_filter = ('estado', 'fecha_pedido')
    search_fields = ('usuario__username', 'billete__codigo_reserva')

@admin.register(MensajeAboard)
class MensajeAboardAdmin(admin.ModelAdmin):
    list_display = ('id', 'viaje', 'autor_anonimo', 'coche', 'fecha_creacion')
    list_filter = ('fecha_creacion', 'coche')
    search_fields = ('viaje__id', 'autor_anonimo', 'contenido')

# --- NUEVO: CONFIGURACIÓN PARA EL PANEL DE NOTAS DEL MAPA ---
@admin.register(NotaMapa)
class NotaMapaAdmin(admin.ModelAdmin):
    # Mostramos el texto, las coordenadas y el viaje al que pertenece
    list_display = ('id', 'texto', 'viaje', 'latitud', 'longitud', 'fecha_creacion')
    
    # Te permitirá filtrar rápidamente las notas por la fecha o por rutas específicas del viaje
    list_filter = ('fecha_creacion', 'viaje__ruta__origen', 'viaje__ruta__destino')
    
    # Buscador para localizar notas por su contenido o por el ID del viaje
    search_fields = ('texto', 'viaje__id')
    
    # Ponemos la jerarquía de fechas para navegar cómodamente por el histórico
    date_hierarchy = 'fecha_creacion'
    
    class Meta:
        verbose_name = "Nota de Mapa"
        verbose_name_plural = "Notas de Mapas"