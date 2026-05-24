from django.core.management.base import BaseCommand
from gestion_trenes.models import Tren, Asiento

class Command(BaseCommand):
    help = 'Genera de forma automática y masiva los asientos físicos para todos los trenes'

    def handle(self, *args, **options):
        # Tomamos todos los trenes guardados en la base de datos
        trenes = Tren.objects.all()
        
        if not trenes.exists():
            self.stdout.write(self.style.ERROR('❌ No hay trenes en la base de datos. Ejecuta primero "cargar_trenes".'))
            return

        total_asientos_creados = 0
        posiciones = ['VENTANA', 'PASILLO', 'MESA', 'PASILLO', 'VENTANA'] # Patrón de rotación realista

        self.stdout.write(self.style.NOTICE('⏳ Iniciando la generación masiva de asientos...'))

        for tren in trenes:
            # Comprobamos si el tren ya tiene asientos creados para no duplicarlos
            if tren.asientos.exists():
                self.stdout.write(self.style.WARNING(f'⚠️ El tren "{tren.nombre}" ya tiene asientos. Saltando...'))
                continue

            asientos_a_crear = []

            # 1. GENERAMOS COCHES DE CLASE PREFERENTE (Coches 1 y 2 - 40 asientos por coche)
            for coche in [1, 2]:
                for num in range(1, 41):
                    posicion_actual = posiciones[num % len(posiciones)]
                    asientos_a_crear.append(Asiento(
                        tren=tren,
                        coche=coche,
                        numero=str(num),
                        posicion=posicion_actual,
                        clase='PREFERENTE'
                    ))

            # 2. GENERAMOS COCHES DE CLASE TURISTA (Coches 3, 4, 5 y 6 - 60 asientos por coche)
            for coche in [3, 4, 5, 6]:
                for num in range(1, 61):
                    posicion_actual = posiciones[num % len(posiciones)]
                    asientos_a_crear.append(Asiento(
                        tren=tren,
                        coche=coche,
                        numero=str(num),
                        posicion=posicion_actual,
                        clase='TURISTA'
                    ))

            # Inserción masiva ultra rápida en SQLite mediante bulk_create
            Asiento.objects.bulk_create(asientos_a_crear)
            total_asientos_creados += len(asientos_a_crear)
            
            self.stdout.write(self.style.SUCCESS(f'✅ Generados {len(asientos_a_crear)} asientos para el tren: {tren.nombre}'))

        self.stdout.write(self.style.SUCCESS(f'\n🚀 ¡Proceso completado! Se han inyectado {total_asientos_creados} asientos en total.'))