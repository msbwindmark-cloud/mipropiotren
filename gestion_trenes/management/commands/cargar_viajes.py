import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from gestion_trenes.models import Ruta, Tren, Viaje

class Command(BaseCommand):
    help = 'Genera y programa viajes aleatorios para los próximos 7 días cruzando rutas y trenes'

    def handle(self, *args, **options):
        rutas = Ruta.objects.all()
        trenes = Tren.objects.all()

        if not rutas.exists() or not trenes.exists():
            self.stdout.write(self.style.ERROR(
                '❌ Necesitas tener rutas y trenes guardados primero. '
                'Ejecuta "cargar_rutas" y "cargar_trenes" antes.'
            ))
            return

        self.stdout.write(self.style.NOTICE('⏳ Programando cuadrante de viajes para la próxima semana...'))
        
        ahora = timezone.now()
        viajes_creados = 0

        # Vamos a programar viajes para los próximos 7 días
        for dias_en_futuro in range(1, 8):
            fecha_viaje = ahora + timedelta(days=dias_en_futuro)
            
            # Generamos 5 viajes por cada día de la semana (35 viajes en total)
            for _ in range(5):
                ruta_aleatoria = random.choice(rutas)
                tren_aleatorio = random.choice(trenes)

                # Definimos horas de salida realistas (entre las 06:00 y las 21:00)
                hora_salida = fecha_viaje.replace(
                    hour=random.randint(6, 21), 
                    minute=random.choice([0, 15, 30, 45]), 
                    second=0, 
                    microsecond=0
                )

                # Calculamos una hora de llegada estimada basada en la distancia (media de 200 km/h)
                horas_duracion = max(1, round(ruta_aleatoria.distancia_km / 200))
                hora_llegada = hora_salida + timedelta(hours=horas_duracion)

                # Calculamos un precio específico que varíe un poco respecto al precio base de la ruta
                variacion_precio = random.uniform(0.9, 1.2) # +/- un pequeño porcentaje
                precio_final = round(float(ruta_aleatoria.precio_base) * variacion_precio, 2)

                # Evitamos duplicar exactamente el mismo viaje en el mismo minuto con el mismo tren
                viaje_existe = Viaje.objects.filter(
                    tren=tren_aleatorio,
                    hora_salida=hora_salida
                ).exists()

                if not viaje_existe:
                    Viaje.objects.create(
                        ruta=ruta_aleatoria,
                        tren=tren_aleatorio,
                        hora_salida=hora_salida,
                        hora_llegada=hora_llegada,
                        precio_especifico=precio_final  # ✅ Corregido con la 'e'
                    )
                    viajes_creados += 1

        self.stdout.write(self.style.SUCCESS(
            f'\n🚀 ¡Planificación completada! Se han programado {viajes_creados} viajes internacionales en tu sistema.'
        ))