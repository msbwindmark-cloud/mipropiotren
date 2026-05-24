import json
from django.core.management.base import BaseCommand
from gestion_trenes.models import Ruta

class Command(BaseCommand):
    help = 'Carga 18 rutas ferroviarias europeas con coordenadas GeoJSON detalladas'

    def handle(self, *args, **options):
        nuevas_rutas = [
            # --- LAS 3 ORIGINALES ---
            {
                "origen": "París", "destino": "Algeciras", "distancia_km": 1850.5, "precio_base": 120.00,
                "coordenadas": [[2.3522, 48.8566], [4.8357, 45.7640], [-0.5792, 44.8378], [-1.7893, 43.3390], [-3.7037, 40.4167], [-4.7794, 37.8882], [-5.4475, 36.1276]]
            },
            {
                "origen": "Madrid", "destino": "Barcelona", "distancia_km": 621.0, "precio_base": 45.50,
                "coordenadas": [[-3.7037, 40.4167], [-0.8773, 41.6488], [0.6206, 41.6176], [1.2445, 41.1187], [2.1734, 41.3851]]
            },
            {
                "origen": "Sevilla", "destino": "Valencia", "distancia_km": 650.0, "precio_base": 55.00,
                "coordenadas": [[-5.9845, 37.3891], [-4.7794, 37.8882], [-3.9290, 38.9865], [-2.1381, 40.0704], [-0.3763, 39.4699]]
            },

            # --- 15 NUEVAS RUTAS POR TODA EUROPA ---
            {
                "origen": "Londres", "destino": "París", "distancia_km": 492.0, "precio_base": 69.00,
                "coordenadas": [[-0.1276, 51.5074], [1.1345, 51.1279], [1.7486, 50.9782], [2.3522, 48.8566]] # Cruza por el Eurotúnel (Calais)
            },
            {
                "origen": "París", "destino": "Ámsterdam", "distancia_km": 508.0, "precio_base": 55.00,
                "coordenadas": [[2.3522, 48.8566], [4.3517, 50.8503], [4.4777, 51.9244], [4.8952, 52.3702]] # París - Bruselas - Rotterdam - Ámsterdam
            },
            {
                "origen": "París", "destino": "Berlín", "distancia_km": 1054.0, "precio_base": 89.00,
                "coordenadas": [[2.3522, 48.8566], [6.1319, 49.6116], [8.6821, 50.1109], [12.3731, 51.3396], [13.4050, 52.5200]] # París - Luxemburgo - Frankfurt - Leipzig - Berlín
            },
            {
                "origen": "Berlín", "destino": "Praga", "distancia_km": 350.0, "precio_base": 29.00,
                "coordenadas": [[13.4050, 52.5200], [13.7373, 51.0504], [14.0734, 50.6588], [14.4378, 50.0755]] # Berlín - Dresde - Praga
            },
            {
                "origen": "Praga", "destino": "Viena", "distancia_km": 330.0, "precio_base": 34.00,
                "coordenadas": [[14.4378, 50.0755], [16.5986, 49.1951], [16.3738, 48.2082]] # Praga - Brno - Viena
            },
            {
                "origen": "Viena", "destino": "Budapest", "distancia_km": 243.0, "precio_base": 19.90,
                "coordenadas": [[16.3738, 48.2082], [17.1077, 48.1458], [19.0402, 47.4979]] # Viena - Bratislava - Budapest
            },
            {
                "origen": "Roma", "destino": "Milán", "distancia_km": 572.0, "precio_base": 49.00,
                "coordenadas": [[12.4964, 41.9028], [11.2558, 43.7696], [11.3426, 44.4949], [9.1900, 45.4642]] # Roma - Florencia - Bolonia - Milán (Frecciarossa)
            },
            {
                "origen": "Milán", "destino": "Zúrich", "distancia_km": 280.0, "precio_base": 39.00,
                "coordenadas": [[9.1900, 45.4642], [8.9511, 46.0037], [8.6444, 46.6231], [8.5417, 47.3769]] # Cruza los Alpes (Túnel de San Gotardo)
            },
            {
                "origen": "Fráncfort", "destino": "Múnich", "distancia_km": 393.0, "precio_base": 42.00,
                "coordenadas": [[8.6821, 50.1109], [9.9534, 49.7913], [11.0767, 49.4464], [11.5820, 48.1351]] # Frankfurt - Wurzburgo - Núremberg - Múnich (ICE)
            },
            {
                "origen": "Múnich", "destino": "Venecia", "distancia_km": 541.0, "precio_base": 59.00,
                "coordenadas": [[11.5820, 48.1351], [11.4041, 47.2692], [11.3548, 46.4908], [12.2430, 45.6661], [12.3155, 45.4408]] # Múnich - Innsbruck - Bolzano - Treviso - Venecia (Ruta del Brennero)
            },
            {
                "origen": "Ámsterdam", "destino": "Copenhague", "distancia_km": 800.0, "precio_base": 79.00,
                "coordenadas": [[4.8952, 52.3702], [7.1822, 53.3670], [9.9800, 53.5511], [9.4300, 54.7800], [12.5683, 55.6761]] # Ámsterdam - Bremen - Hamburgo - Flensburgo - Copenhague
            },
            {
                "origen": "Lisboa", "destino": "Madrid", "distancia_km": 625.0, "precio_base": 35.00,
                "coordenadas": [[-9.1393, 38.7223], [-7.9100, 38.5700], [-6.9706, 38.8794], [-5.8614, 39.1511], [-3.7037, 40.4167]] # Lisboa - Évora - Badajoz - Mérida - Madrid (Tren Hotel / Enlace)
            },
            {
                "origen": "Barcelona", "destino": "Lyon", "distancia_km": 640.0, "precio_base": 59.00,
                "coordenadas": [[2.1734, 41.3851], [2.8252, 41.9794], [2.8837, 42.6976], [3.8767, 43.6108], [4.8357, 45.7640]] # Barcelona - Girona - Perpiñán - Montpellier - Lyon (AVE Internacional)
            },
            {
                "origen": "Varsovia", "destino": "Berlín", "distancia_km": 570.0, "precio_base": 39.00,
                "coordenadas": [[21.0122, 52.2297], [16.9252, 52.4064], [14.5510, 52.3412], [13.4050, 52.5200]] # Varsovia - Poznan - Frankfurt del Óder - Berlín (EuroCity)
            },
            {
                "origen": "Bruselas", "destino": "Londres", "distancia_km": 373.0, "precio_base": 59.00,
                "coordenadas": [[4.3517, 50.8503], [3.2242, 51.2089], [1.7486, 50.9782], [-0.1276, 51.5074]] # Bruselas - Brujas - Calais - Eurotúnel - Londres (Eurostar)
            }
        ]

        # Inserción masiva de todo el listado europeo
        for datos in nuevas_rutas:
            geojson_estructura = {
                "type": "FeatureCollection",
                "features": [{
                    "type": "Feature",
                    "properties": {},
                    "geometry": {
                        "type": "LineString",
                        "coordinates": datos["coordenadas"]
                    }
                }]
            }

            nueva_ruta, creado = Ruta.objects.get_or_create(
                origen=datos["origen"],
                destino=datos["destino"],
                defaults={
                    'distancia_km': datos["distancia_km"],
                    'precio_base': datos["precio_base"],
                    'geometria_geojson': json.dumps(geojson_estructura)
                }
            )

            if creado:
                self.stdout.write(self.style.SUCCESS(f'✅ Creada con éxito: {datos["origen"]} ➔ {datos["destino"]}'))
            else:
                self.stdout.write(self.style.WARNING(f'⚠️ Ya existía en BD: {datos["origen"]} ➔ {datos["destino"]}'))
                
        self.stdout.write(self.style.SUCCESS('\n🚀 ¡Inyección masiva europea de 18 rutas terminada con éxito!'))