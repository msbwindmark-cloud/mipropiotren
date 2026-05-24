from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from gestion_trenes.models import Tren, Asiento, Ruta, Viaje

class Command(BaseCommand):
    help = 'Crea datos semilla para la aplicación de trenes (Rutas, Trenes, Asientos, Viajes)'

    def handle(self, *args, **kwargs):
        self.stdout.write('Generando datos semilla...')

        # 1. Crear Trenes
        tren_ave = Tren.objects.create(nombre="AVE S-103", modelo="AVE", activo=True)
        tren_alvia = Tren.objects.create(nombre="Alvia S-130", modelo="ALVIA", activo=True)
        
        # 2. Crear Asientos para el AVE (2 coches, 10 asientos por coche)
        for coche in range(1, 3):
            for i in range(1, 11):
                Asiento.objects.create(
                    tren=tren_ave, coche=coche, numero=f"{i}A", 
                    posicion='VENTANA' if i % 2 == 0 else 'PASILLO', 
                    clase='TURISTA' if coche == 2 else 'PREFERENTE'
                )
                
        # Asientos para Alvia
        for coche in range(1, 2):
            for i in range(1, 11):
                Asiento.objects.create(
                    tren=tren_alvia, coche=coche, numero=f"{i}B", 
                    posicion='VENTANA', clase='TURISTA'
                )

        # 3. Crear Rutas (GeoJSON simplificados de ejemplo)
        ruta_madrid_sevilla = Ruta.objects.create(
            origen="Madrid Puerta de Atocha",
            destino="Sevilla Santa Justa",
            precio_base=60.00,
            geometria_geojson='{"type":"FeatureCollection","features":[{"type":"Feature","properties":{},"geometry":{"type":"LineString","coordinates":[[-3.6923,40.4065],[-3.9859,39.8628],[-4.7794,37.8882],[-5.9757,37.3914]]}}]}'
        )
        
        ruta_bcn_zgz = Ruta.objects.create(
            origen="Barcelona Sants",
            destino="Zaragoza Delicias",
            precio_base=45.00,
            geometria_geojson='{"type":"FeatureCollection","features":[{"type":"Feature","properties":{},"geometry":{"type":"LineString","coordinates":[[2.1400,41.3790],[1.2445,41.1167],[-0.9000,41.6500]]}}]}'
        )

        # 4. Crear Viajes
        ahora = timezone.now()
        Viaje.objects.create(
            ruta=ruta_madrid_sevilla, tren=tren_ave,
            hora_salida=ahora + timedelta(days=1, hours=10),
            hora_llegada=ahora + timedelta(days=1, hours=12, minutes=30),
            precio_especifico=65.50
        )
        
        Viaje.objects.create(
            ruta=ruta_bcn_zgz, tren=tren_alvia,
            hora_salida=ahora + timedelta(days=2, hours=9),
            hora_llegada=ahora + timedelta(days=2, hours=10, minutes=45),
            precio_especifico=45.00
        )

        self.stdout.write(self.style.SUCCESS('¡Datos semilla generados con éxito!'))
