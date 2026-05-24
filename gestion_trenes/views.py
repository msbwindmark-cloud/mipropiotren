from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib import messages
from .models import Viaje, Billete, Asiento, Ruta, Tren, Reclamacion, PedidoCafeteria, MensajeAboard, NotaMapa
import json
import uuid
from .forms import RegistroUsuarioForm
from .services import procesar_pago_y_enviar_ticket
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt





def inicio(request):
    viajes = Viaje.objects.all().order_by('hora_salida')
    # Billetes que otros usuarios han puesto a subasta
    subastas = Billete.objects.filter(estado='SUBASTA')
    if request.user.is_authenticated:
        subastas = subastas.exclude(usuario=request.user)
    return render(request, 'trenes/inicio.html', {
        'viajes': viajes,
        'subastas': subastas
    })

def registro(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registro exitoso. ¡Bienvenido!")
            return redirect('inicio')
    else:
        form = RegistroUsuarioForm()
    return render(request, 'registration/registro.html', {'form': form})

@login_required
def panel_usuario(request):
    billetes = Billete.objects.filter(usuario=request.user).order_by('-fecha_reserva')
    reclamaciones = Reclamacion.objects.filter(usuario=request.user).order_by('-fecha_creacion')
    pedidos_bistro = PedidoCafeteria.objects.filter(usuario=request.user).order_by('-fecha_pedido')
    
    # Billetes activos en el tren en este momento (pueden pedir en cafetería)
    billetes_utilizados = billetes.filter(estado='UTILIZADO')
    
    # 🏆 Lógica de Gamificación (Eco-Pasaporte)
    validos = billetes.filter(estado__in=['PAGADO', 'UTILIZADO', 'REEMBOLSADO'])
    eco_puntos = 0
    for b in validos:
        eco_puntos += b.viaje.ruta.distancia_km
        if b.compensacion_co2:
            eco_puntos += 50
            
    # Desafíos ecológicos semanales
    desafios = [
        {
            'nombre': 'Planeta Sano 🌱',
            'desc': 'Compensa el CO2 de al menos un viaje.',
            'completado': validos.filter(compensacion_co2=True).exists(),
            'premio': '+100 Ptos'
        },
        {
            'nombre': 'Viajero Madrugador 🌅',
            'desc': 'Realiza un viaje con salida antes de las 10:00 AM.',
            'completado': any(b.viaje.hora_salida.hour < 10 for b in validos),
            'premio': '+150 Ptos'
        },
        {
            'nombre': 'Alta Velocidad ⚡',
            'desc': 'Viaja en un tren de modelo AVE.',
            'completado': validos.filter(viaje__tren__modelo='AVE').exists(),
            'premio': '+200 Ptos'
        }
    ]
    
    # Sumar puntos de desafíos completados
    if desafios[0]['completado']: eco_puntos += 100
    if desafios[1]['completado']: eco_puntos += 150
    if desafios[2]['completado']: eco_puntos += 200
            
    nivel = (eco_puntos // 1000) + 1
    progreso_nivel = eco_puntos % 1000
    porcentaje_progreso = int((progreso_nivel / 1000) * 100)
    
    # Medallas
    insignias = []
    if validos.filter(compensacion_co2=True).exists():
        insignias.append({'nombre': 'Brote Verde 🌱', 'desc': 'Por compensar tu huella de carbono.'})
    if validos.count() >= 3:
        insignias.append({'nombre': 'Viajero Frecuente 🚄', 'desc': 'Has reservado 3 o más viajes.'})
    if validos.filter(viaje__tren__modelo='AVE').exists():
        insignias.append({'nombre': 'Guerrero del AVE ⚡', 'desc': 'Has viajado en alta velocidad.'})
    
    # 🌲 Estadísticas Globales del Bosque Sostenible
    total_km = sum(b.viaje.ruta.distancia_km for b in Billete.objects.filter(estado__in=['PAGADO', 'UTILIZADO']))
    co2_ahorrado = round(total_km * 0.12, 1)
    arboles_equivalentes = Billete.objects.filter(compensacion_co2=True).count() + (total_km // 100)
    
    # 💬 Diario de a Bordo: Obtener mensajes de los trenes en los que viaja el usuario
    mensajes_viajes = {}
    for b in billetes_utilizados:
        mensajes_viajes[b.codigo_reserva] = b.viaje.mensajes_abordo.all().order_by('-fecha_creacion')[:8]
    
    # Datos para el Chart de quesos (por estado de billete)
    estados_count = {'PAGADO': 0, 'PENDIENTE': 0, 'ANULADO': 0, 'UTILIZADO': 0}
    for b in billetes:
        if b.estado in estados_count:
            estados_count[b.estado] += 1
            
    chart_data = json.dumps({
        'labels': ['Pagado', 'Pendiente', 'Anulado', 'A Bordo'],
        'data': [estados_count['PAGADO'], estados_count['PENDIENTE'], estados_count['ANULADO'], estados_count['UTILIZADO']],
        'colors': ['#10b981', '#f59e0b', '#ef4444', '#6b7280']
    })
    
    todos_los_billetes = None
    if request.user.is_staff:
        todos_los_billetes = Billete.objects.all().order_by('-fecha_reserva')
        
    return render(request, 'trenes/panel.html', {
        'billetes': billetes,
        'reclamaciones': reclamaciones,
        'pedidos_bistro': pedidos_bistro,
        'billetes_utilizados': billetes_utilizados,
        'eco_puntos': eco_puntos,
        'nivel': nivel,
        'progreso_nivel': progreso_nivel,
        'porcentaje_progreso': porcentaje_progreso,
        'insignias': insignias,
        'desafios': desafios,
        'total_km': total_km,
        'co2_ahorrado': co2_ahorrado,
        'arboles_equivalentes': arboles_equivalentes,
        'mensajes_viajes': mensajes_viajes,
        'chart_data': chart_data,
        'todos_los_billetes': todos_los_billetes
    })

@login_required
def mapa_rutas(request, viaje_id):
    viaje = get_object_or_404(Viaje, id=viaje_id)
    
    import requests
    
    # 1. Extraer coordenadas de Origen y Destino desde el GeoJSON
    try:
        geojson = json.loads(viaje.ruta.geometria_geojson)
        coordenadas = geojson['coordinates']
        
        # Origen (Primer punto)
        lon_origen, lat_origen = coordenadas[0][0], coordenadas[0][1]
        # Destino (Último punto)
        lon_destino, lat_destino = coordenadas[-1][0], coordenadas[-1][1]
    except Exception:
        # Coordenadas por defecto si falla el GeoJSON (Madrid y Sevilla)
        lat_origen, lon_origen = 40.4167, -3.7037
        lat_destino, lon_destino = 37.3828, -5.9731

    # Función interna auxiliar para no duplicar el código de llamadas a la API
    def obtener_clima_real(lat, lon):
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,weather_code"
        clima_defecto = {'temp': '--°C', 'icon': '❓', 'desc': 'No disponible'}
        try:
            respuesta = requests.get(url, timeout=3)
            if respuesta.status_code == 200:
                datos = respuesta.json()
                temp = datos['current']['temperature_2m']
                code = datos['current']['weather_code']
                
                if code == 0: icon, desc = '☀️', 'Despejado'
                elif code in [1, 2, 3]: icon, desc = '⛅', 'Parcialmente Nublado'
                elif code in [45, 48]: icon, desc = '🌫️', 'Niebla'
                elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]: icon, desc = '🌧️', 'Lluvia'
                elif code in [71, 73, 75, 85, 86]: icon, desc = '❄️', 'Nieve'
                elif code in [95, 96, 99]: icon, desc = '⛈️', 'Tormenta'
                else: icon, desc = '☁️', 'Nublado'
                
                return {'temp': f"{round(temp)}°C", 'icon': icon, 'desc': desc}
        except requests.RequestException:
            pass
        return clima_defecto

    # 2. Consultar el clima de ambos puntos
    clima_origen = obtener_clima_real(lat_origen, lon_origen)
    clima_destino = obtener_clima_real(lat_destino, lon_destino)
    
    # 3. Mantener tus cálculos ecológicos originales intactos
    distancia = viaje.ruta.distancia_km
    co2_coche = distancia * 0.15
    co2_tren = distancia * 0.03
    co2_ahorrado = round(co2_coche - co2_tren, 1)
    arboles = round(co2_ahorrado / 15)
    
    # --- COOL STUFF: Consultar notas guardadas en la base de datos para este viaje ---
    notas_guardadas = viaje.notas.all().values('texto', 'latitud', 'longitud')
    notas_json = json.dumps(list(notas_guardadas))
    
    return render(request, 'trenes/mapa_rutas.html', {
        'ruta': viaje.ruta,
        'viaje': viaje,
        'clima_origen': clima_origen,   # Enviado al HTML
        'clima_destino': clima_destino, # Enviado al HTML
        'co2_ahorrado': co2_ahorrado,
        'arboles': arboles,
        'notas_guardadas_json': notas_json  # <-- Enviamos el JSON de las notas guardadas al mapa
    })

@login_required
def seleccionar_asiento(request, viaje_id):
    viaje = get_object_or_404(Viaje, id=viaje_id)
    
    # Se obtienen todos los asientos físicos del tren
    todos_asientos = Asiento.objects.filter(tren=viaje.tren).order_by('coche', 'numero')
    
    # Mapeamos qué asientos están reservados y con qué preferencia social
    reservas_activas = Billete.objects.filter(
        viaje=viaje
    ).exclude(estado='ANULADO')
    
    mapa_reservas = {r.asiento_id: r for r in reservas_activas}
    
    asientos_decorados = []
    for asiento in todos_asientos:
        reserva = mapa_reservas.get(asiento.id)
        asientos_decorados.append({
            'obj': asiento,
            'ocupado': reserva is not None,
            'preferencia': reserva.get_preferencia_pasajero_display() if reserva else None,
            'pref_code': reserva.preferencia_pasajero if reserva else None,
            'id': asiento.id
        })
        
    preferencias_form = Billete.PREFERENCIAS_CHOICES
        
    return render(request, 'trenes/seleccionar_asiento.html', {
        'viaje': viaje,
        'asientos': asientos_decorados,
        'preferencias': preferencias_form
    })

@login_required
def crear_reserva(request, viaje_id):
    viaje = get_object_or_404(Viaje, id=viaje_id)
    if request.method == 'POST':
        asiento_id = request.POST.get('asiento_id')
        preferencia = request.POST.get('preferencia_pasajero', 'NINGUNA')
        asiento = get_object_or_404(Asiento, id=asiento_id, tren=viaje.tren)
        
        # Verificar doble reserva concurrente
        colision = Billete.objects.filter(viaje=viaje, asiento=asiento).exclude(estado='ANULADO').exists()
        if colision:
            messages.error(request, "Lo sentimos, el asiento acaba de ser reservado por otro usuario.")
            return redirect('seleccionar_asiento', viaje_id=viaje.id)
            
        codigo = f"TRN-{uuid.uuid4().hex[:8].upper()}"
        billete = Billete.objects.create(
            usuario=request.user,
            viaje=viaje,
            asiento=asiento,
            codigo_reserva=codigo,
            estado='PENDIENTE',
            preferencia_pasajero=preferencia
        )
        return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)
    return redirect('seleccionar_asiento', viaje_id=viaje.id)

@login_required
def detalle_reserva(request, codigo_reserva):
    if request.user.is_staff:
        billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva)
    else:
        billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    
    # Calcular Ahorro Ecológico
    distancia = billete.viaje.ruta.distancia_km
    co2_ahorrado = round(distancia * 0.12, 1)
    
    # Verificar si el viaje tiene retrasos y si aplica reembolso
    incidencias = billete.viaje.incidencias.all()
    retraso = sum(i.retraso_estimado_minutos for i in incidencias)
    aplica_reembolso = (retraso >= 30) and (billete.estado in ['PAGADO', 'UTILIZADO'])
    
    from decimal import Decimal
    precio_total = billete.viaje.precio_especifico
    if billete.compensacion_co2:
        precio_total += Decimal('1.50')
    
    return render(request, 'trenes/detalle_reserva.html', {
        'billete': billete,
        'co2_ahorrado': co2_ahorrado,
        'retraso': retraso,
        'aplica_reembolso': aplica_reembolso,
        'precio_total': precio_total
    })

@login_required
def pagar_reserva(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    if request.method == 'POST':
        offset = request.POST.get('compensacion_co2') == 'on'
        if offset:
            billete.compensacion_co2 = True
            billete.save()
            
        # Simular pago
        procesar_pago_y_enviar_ticket(billete)
        messages.success(request, "Pago completado. Se ha enviado el billete a su correo electrónico.")
        return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)
    return render(request, 'trenes/pagar_reserva.html', {'billete': billete})

@login_required
def modificar_reserva(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    
    if not billete.puede_modificarse_o_anularse():
        messages.error(request, "Un billete pagado no puede modificarse. Contacte con atención al cliente.")
        return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)
        
    if request.method == 'POST':
        nuevo_asiento_id = request.POST.get('nuevo_asiento_id')
        nuevo_asiento = get_object_or_404(Asiento, id=nuevo_asiento_id, tren=billete.viaje.tren)
        
        # Guardar cambios
        billete.asiento = nuevo_asiento
        billete.save()
        messages.success(request, "El asiento de su reserva ha sido modificado correctamente.")
        return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)
        
    asientos_libres = billete.viaje.obtener_asientos_disponibles()
    return render(request, 'trenes/modificar.html', {'billete': billete, 'asientos_libres': asientos_libres})

@login_required
def anular_reserva(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    
    if not billete.puede_modificarse_o_anularse():
        messages.error(request, "No se puede anular un billete que ya ha sido abonado formalmente.")
        return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)
        
    billete.estado = 'ANULADO'
    billete.save()
    messages.success(request, "Su reserva ha sido anulada con éxito sin cargos.")
    return redirect('panel_usuario')

def imprimir_billete(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    if billete.estado != 'PAGADO':
        messages.error(request, "El billete no está pagado.")
        return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)
    
    # Generar QR for preview
    import qrcode
    import io
    import base64
    qr_data = f"https://tusistemadetrenes.com/verificar/billete/{billete.codigo_reserva}/"
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(qr_data)
    qr.make(fit=True)
    img_stream = io.BytesIO()
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(img_stream, format="PNG")
    img_stream.seek(0)
    qr_base64 = base64.b64encode(img_stream.getvalue()).decode('utf-8')
    
    return render(request, 'trenes/imprimir_billete.html', {'billete': billete, 'qr_image_base64': qr_base64})

@login_required
def crear_reclamacion(request, codigo_reserva):
    import uuid
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    if request.method == 'POST':
        asunto = request.POST.get('asunto')
        mensaje = request.POST.get('mensaje')
        if asunto and mensaje:
            Reclamacion.objects.create(
                usuario=request.user,
                billete=billete,
                asunto=asunto,
                mensaje=mensaje
            )
            messages.success(request, f"Tu reclamación sobre el billete {billete.codigo_reserva} ha sido enviada con éxito.")
            return redirect('panel_usuario')
        else:
            messages.error(request, "Todos los campos son obligatorios.")
            
    return render(request, 'trenes/crear_reclamacion.html', {'billete': billete})

@login_required
def descargar_billete_pdf(request, codigo_reserva):
    import io
    import base64
    import qrcode
    from django.http import HttpResponse
    from django.template.loader import render_to_string
    
    if request.user.is_staff:
        billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva)
    else:
        billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    if billete.estado not in ['PAGADO', 'UTILIZADO']:
        messages.error(request, "Solo puedes descargar el PDF de billetes pagados.")
        return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)
        
    qr_data = request.build_absolute_uri(f"/verificar/billete/{billete.codigo_reserva}/")
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(qr_data)
    qr.make(fit=True)
    img_stream = io.BytesIO()
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(img_stream, format="PNG")
    img_stream.seek(0)
    qr_base64 = base64.b64encode(img_stream.getvalue()).decode('utf-8')
    
    html_string = render_to_string('trenes/imprimir_billete.html', {'billete': billete, 'qr_image_base64': qr_base64})
    
    try:
        from weasyprint import HTML
        html = HTML(string=html_string, base_url=request.build_absolute_uri())
        pdf = html.write_pdf()
        
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="Billete_{billete.codigo_reserva}.pdf"'
        return response
    except ImportError:
        # Fallback ultra-seguro y rápido para sistemas que no tienen weasyprint instalado (como entornos de desarrollo Windows)
        response = HttpResponse(html_string)
        return response

# Nota: Esta vista la ideal sería protegerla solo para Staff (Revisores) con @user_passes_test(lambda u: u.is_staff)
@login_required
def verificar_billete(request, codigo_reserva):
    # En un entorno real, solo los administradores podrían hacer esto. Aquí lo dejamos accesible para la demo si estás logueado como admin.
    if not request.user.is_staff:
        messages.error(request, "Acceso denegado. Solo personal autorizado.")
        return redirect('inicio')
        
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva)
    context = {'billete': billete, 'ya_validado': False, 'validacion_exitosa': False}
    
    if billete.estado == 'UTILIZADO':
        context['ya_validado'] = True
    elif request.method == 'POST' and billete.estado == 'PAGADO':
        billete.estado = 'UTILIZADO'
        billete.save()
        context['validacion_exitosa'] = True
        
    return render(request, 'trenes/verificar_billete.html', context)

@login_required
def poner_en_subasta(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    if billete.estado == 'PAGADO':
        billete.estado = 'SUBASTA'
        billete.save()
        messages.success(request, "Tu billete ha sido puesto en la bolsa de subastas. Si alguien lo compra, recuperarás tu dinero.")
    else:
        messages.error(request, "Solo puedes subastar billetes pagados.")
    return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)

@login_required
def comprar_subasta(request, codigo_reserva):
    billete_original = get_object_or_404(Billete, codigo_reserva=codigo_reserva, estado='SUBASTA')
    if billete_original.usuario == request.user:
        messages.error(request, "No puedes comprar tu propia subasta.")
        return redirect('inicio')
        
    # Transferir billete: reembolsar al usuario original y asignar al nuevo
    usuario_vendedor = billete_original.usuario
    billete_original.usuario = request.user
    billete_original.estado = 'PAGADO'
    # Generar nuevo código de reserva
    import uuid
    billete_original.codigo_reserva = f"TRN-{uuid.uuid4().hex[:8].upper()}"
    billete_original.save()
    
    messages.success(request, f"¡Enhorabuena! Has comprado un billete subastado con descuento. Localizador: {billete_original.codigo_reserva}")
    return redirect('detalle_reserva', codigo_reserva=billete_original.codigo_reserva)

@login_required
def solicitar_reembolso_retraso(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    # Buscar si el viaje tiene incidencias con retrasos
    incidencias = billete.viaje.incidencias.all()
    retraso = sum(i.retraso_estimado_minutos for i in incidencias)
    
    if retraso >= 30:
        billete.estado = 'REEMBOLSADO'
        billete.save()
        messages.success(request, f"¡Reembolso aprobado! Debido al retraso de {retraso} minutos, se ha devuelto el importe a tu cuenta.")
    else:
        messages.error(request, "No aplica reembolso. El tren no registra retraso mayor a 30 minutos.")
        
    return redirect('detalle_reserva', codigo_reserva=billete.codigo_reserva)

@login_required
def realizar_pedido_cafeteria(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user, estado='UTILIZADO')
    if request.method == 'POST':
        productos = request.POST.getlist('productos')
        if productos:
            items_str = ", ".join(productos)
            PedidoCafeteria.objects.create(
                usuario=request.user,
                billete=billete,
                items=items_str
            )
            messages.success(request, "¡Pedido enviado a cocina! El personal de a bordo te lo traerá al asiento en breves minutos.")
        else:
            messages.error(request, "Debes seleccionar al menos un producto.")
    return redirect('panel_usuario')

@login_required
def exportar_historial_excel(request):
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="historial_viajes.csv"'
    
    # Añadir BOM para que Excel detecte utf-8 correctamente
    response.write('\ufeff'.encode('utf8'))
    
    writer = csv.writer(response, delimiter=';')
    writer.writerow([
        'Código Reserva', 'Origen', 'Destino', 'Fecha Salida', 'Fecha Llegada', 
        'Tren', 'Coche', 'Asiento', 'Precio (€)', 'Preferencia Pasajero', 
        'Compensación CO2', 'Estado'
    ])
    
    billetes = Billete.objects.filter(usuario=request.user).order_by('-fecha_reserva')
    for b in billetes:
        writer.writerow([
            b.codigo_reserva,
            b.viaje.ruta.origen,
            b.viaje.ruta.destino,
            b.viaje.hora_salida.strftime('%d/%m/%Y %H:%M'),
            b.viaje.hora_llegada.strftime('%d/%m/%Y %H:%M'),
            b.viaje.tren.nombre,
            b.asiento.coche,
            b.asiento.numero,
            b.viaje.precio_especifico + (1.50 if b.compensacion_co2 else 0),
            b.get_preferencia_pasajero_display(),
            'SI' if b.compensacion_co2 else 'NO',
            b.get_estado_display()
        ])
    return response

@login_required
def descargar_factura(request, codigo_reserva):
    from decimal import Decimal
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user)
    precio_base = billete.viaje.precio_especifico
    compensacion = Decimal('1.50') if billete.compensacion_co2 else Decimal('0.00')
    total = precio_base + compensacion
    
    # 10% IVA incluido en el total de transporte de pasajeros
    iva = round(total * Decimal('0.10'), 2)
    subtotal = total - iva
    
    return render(request, 'trenes/factura.html', {
        'billete': billete,
        'precio_base': precio_base,
        'compensacion': compensacion,
        'subtotal': subtotal,
        'iva': iva,
        'total': total
    })

@login_required
def publicar_mensaje_abordo(request, codigo_reserva):
    billete = get_object_or_404(Billete, codigo_reserva=codigo_reserva, usuario=request.user, estado='UTILIZADO')
    if request.method == 'POST':
        contenido = request.POST.get('contenido', '').strip()
        autor = request.POST.get('autor_anonimo', '').strip() or 'Pasajero Anónimo'
        if contenido:
            MensajeAboard.objects.create(
                viaje=billete.viaje,
                usuario=request.user,
                autor_anonimo=autor,
                coche=billete.asiento.coche,
                contenido=contenido
            )
            messages.success(request, "¡Tu mensaje ha sido compartido en el Diario de a Bordo!")
        else:
            messages.error(request, "El mensaje no puede estar vacío.")
    return redirect('panel_usuario')



@csrf_exempt
def guardar_nota_mapa(request, viaje_id):
    if request.method == 'POST':
        viaje = get_object_or_404(Viaje, id=viaje_id)
        data = json.loads(request.body)
        
        # Registramos la nueva chincheta en la base de datos
        nota = NotaMapa.objects.create(
            viaje=viaje,
            texto=data.get('texto'),
            latitud=float(data.get('latitud')),
            longitud=float(data.get('longitud'))
        )
        return JsonResponse({'status': 'ok', 'nota_id': nota.id})
    return JsonResponse({'status': 'error'}, status=400)