from django.core.management.base import BaseCommand
from gestion_trenes.models import Tren

class Command(BaseCommand):
    help = 'Carga una flota de 15 trenes de alta velocidad europeos en la base de datos'

    def handle(self, *args, **options):
        # Listado masivo de trenes reales adaptado a tu modelo (solo Nombre y Modelo)
        flota_trenes = [
            {"nombre": "AVE S-103", "modelo": "AVE"},
            {"nombre": "AVE S-112 (Pato)", "modelo": "AVE"},
            {"nombre": "TGV Euroduplex", "modelo": "TGV"},
            {"nombre": "TGV InOui", "modelo": "TGV"},
            {"nombre": "ICE 4 (Baureihe 412)", "modelo": "ICE"},
            {"nombre": "ICE 3 Neo", "modelo": "ICE"},
            {"nombre": "Eurostar e320", "modelo": "Eurostar"},
            {"nombre": "Frecciarossa 1000", "modelo": "Frecciarossa"},
            {"nombre": "Italo AGV 575", "modelo": "Italo"},
            {"nombre": "Thalys PBKA", "modelo": "Thalys"},
            {"nombre": "ÖBB Railjet", "modelo": "Railjet"},
            {"nombre": "Alfa Pendular", "modelo": "Alfa Pendular"},
            {"nombre": "Intercity-Express 2", "modelo": "ICE"},
            {"nombre": "Ouigo España", "modelo": "TGV"},
            {"nombre": "Avlo S-112", "modelo": "AVE"}
        ]

        # Bucle para insertar cada tren evitando duplicados
        for datos_tren in flota_trenes:
            nuevo_tren, creado = Tren.objects.get_or_create(
                nombre=datos_tren["nombre"],
                defaults={
                    'modelo': datos_tren["modelo"]
                }
            )

            if creado:
                self.stdout.write(self.style.SUCCESS(f'🚄 Tren añadido: {datos_tren["nombre"]} ({datos_tren["modelo"]})'))
            else:
                self.stdout.write(self.style.WARNING(f'⚠️ El tren {datos_tren["nombre"]} ya existía en la base de datos.'))

        self.stdout.write(self.style.SUCCESS('\n🚀 ¡Carga masiva de la flota de trenes completada con éxito!'))