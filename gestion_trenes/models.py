from django.db import models
from django.contrib.auth.models import User

class Tren(models.Model):
    MODELOS_CHOICES = [('AVE', 'Alta Velocidad'), ('MD', 'Media Distancia'), ('ALVIA', 'Alvia')]
    nombre = models.CharField(max_length=50, unique=True)
    modelo = models.CharField(max_length=10, choices=MODELOS_CHOICES)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nombre} ({self.get_modelo_display()})"

class Asiento(models.Model):
    POSICION_CHOICES = [('VENTANA', 'Ventana'), ('PASILLO', 'Pasillo'), ('MESA', 'Mesa')]
    CLASE_CHOICES = [('TURISTA', 'Turista'), ('PREFERENTE', 'Preferente')]
    
    tren = models.ForeignKey(Tren, on_delete=models.CASCADE, related_name='asientos')
    numero = models.CharField(max_length=10)
    coche = models.PositiveIntegerField()
    posicion = models.CharField(max_length=10, choices=POSICION_CHOICES)
    clase = models.CharField(max_length=10, choices=CLASE_CHOICES)

    class Meta:
        unique_together = ('tren', 'numero', 'coche')

    def __str__(self):
        return f"Coche {self.coche} - N° {self.numero} ({self.clase})"

class Ruta(models.Model):
    origen = models.CharField(max_length=100)
    destino = models.CharField(max_length=100)
    geometria_geojson = models.TextField(help_text="Coordenadas de la ruta en formato GeoJSON LineString")
    precio_base = models.DecimalField(max_digits=10, decimal_places=2)
    distancia_km = models.PositiveIntegerField(default=350, help_text="Distancia aproximada en kilómetros")

    def __str__(self):
        return f"{self.origen} hacia {self.destino}"

class Viaje(models.Model):
    ruta = models.ForeignKey(Ruta, on_delete=models.CASCADE, related_name='viajes')
    tren = models.ForeignKey(Tren, on_delete=models.CASCADE, related_name='viajes')
    hora_salida = models.DateTimeField()
    hora_llegada = models.DateTimeField()
    precio_especifico = models.DecimalField(max_digits=10, decimal_places=2)

    def obtener_asientos_disponibles(self):
        asientos_ocupados = Billete.objects.filter(viaje=self).exclude(estado='ANULADO').values_list('asiento_id', flat=True)
        return Asiento.objects.filter(tren=self.tren).exclude(id__in=asientos_ocupados)

    def __str__(self):
        return f"Viaje {self.id}: {self.ruta} | {self.hora_salida.strftime('%d/%m/%Y %H:%M')}"

class Billete(models.Model):
    ESTADOS_BILLETE = [
        ('PENDIENTE', 'Pendiente de Pago'),
        ('PAGADO', 'Pagado / Confirmado'),
        ('ANULADO', 'Anulado / Cancelado'),
        ('UTILIZADO', 'Utilizado a Bordo'),
        ('SUBASTA', 'En Subasta (Descuento)'),
        ('REEMBOLSADO', 'Reembolsado por Retraso')
    ]
    
    PREFERENCIAS_CHOICES = [
        ('SILENCIO', 'Silencio / Trabajo 🤫'),
        ('MASCOTA', 'Viajo con Mascota 🐾'),
        ('FAMILIA', 'Viajo en Familia 👨‍👩‍👧‍👦'),
        ('CHARLAR', 'Abierto a Charlar 💬'),
        ('NINGUNA', 'Sin preferencia 🚄')
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='billetes')
    viaje = models.ForeignKey(Viaje, on_delete=models.CASCADE, related_name='billetes')
    asiento = models.ForeignKey(Asiento, on_delete=models.PROTECT, related_name='billetes')
    codigo_reserva = models.CharField(max_length=12, unique=True)
    fecha_reserva = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=15, choices=ESTADOS_BILLETE, default='PENDIENTE')
    preferencia_pasajero = models.CharField(max_length=15, choices=PREFERENCIAS_CHOICES, default='NINGUNA')
    compensacion_co2 = models.BooleanField(default=False)

    def puede_modificarse_o_anularse(self):
        return self.estado == 'PENDIENTE'

    def __str__(self):
        return f"Billete {self.codigo_reserva} - {self.usuario.username}"

class Incidencia(models.Model):
    viaje = models.ForeignKey(Viaje, on_delete=models.CASCADE, related_name='incidencias')
    descripcion = models.TextField()
    retraso_estimado_minutos = models.PositiveIntegerField(default=0)
    fecha_reporte = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Incidencia en Viaje {self.viaje.id}: {self.descripcion[:30]}..."

class Reclamacion(models.Model):
    ESTADOS_RECLAMACION = [
        ('ABIERTA', 'Abierta'),
        ('EN_PROCESO', 'En Proceso'),
        ('RESUELTA', 'Resuelta')
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reclamaciones')
    billete = models.ForeignKey(Billete, on_delete=models.CASCADE, related_name='reclamaciones')
    asunto = models.CharField(max_length=150)
    mensaje = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=20, choices=ESTADOS_RECLAMACION, default='ABIERTA')
    
    def __str__(self):
        return f"Reclamación {self.id} - {self.billete.codigo_reserva}"

class PedidoCafeteria(models.Model):
    ESTADOS_PEDIDO = [
        ('PENDIENTE', 'Pendiente de entrega'),
        ('ENTREGADO', 'Entregado a bordo')
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pedidos_cafeteria')
    billete = models.ForeignKey(Billete, on_delete=models.CASCADE, related_name='pedidos_cafeteria')
    items = models.TextField(help_text="Descripción de los artículos pedidos")
    fecha_pedido = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=15, choices=ESTADOS_PEDIDO, default='PENDIENTE')
    
    def __str__(self):
        return f"Pedido {self.id} - Coche {self.billete.asiento.coche} Seat {self.billete.asiento.numero}"

class MensajeAboard(models.Model):
    viaje = models.ForeignKey(Viaje, on_delete=models.CASCADE, related_name='mensajes_abordo')
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mensajes_abordo')
    autor_anonimo = models.CharField(max_length=50, default="Pasajero Anónimo")
    coche = models.IntegerField(default=1)
    contenido = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Mensaje en Viaje {self.viaje.id} - Coche {self.coche}"

class NotaMapa(models.Model):
    viaje = models.ForeignKey(Viaje, on_delete=models.CASCADE, related_name='notas')
    texto = models.CharField(max_length=255)
    latitud = models.FloatField()
    longitud = models.FloatField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.texto} ({self.latitud}, {self.longitud})"