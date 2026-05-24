import qrcode
import io
import base64
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings

def procesar_pago_y_enviar_ticket(billete):
    # 1. Cambiar el estado del negocio
    billete.estado = 'PAGADO'
    billete.save()
    
    # 2. Crear código QR que almacena el identificador único seguro de la reserva
    qr_data = f"https://tusistemadetrenes.com/verificar/billete/{billete.codigo_reserva}/"
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    img_stream = io.BytesIO()
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(img_stream, format="PNG")
    img_stream.seek(0)
    
    # Codificar imagen QR en Base64 para incrustarla directamente en el HTML imprimible
    qr_base64 = base64.b64encode(img_stream.getvalue()).decode('utf-8')
    
    # 3. Contexto para las plantillas de impresión e email
    contexto = {
        'billete': billete,
        'qr_image_base64': qr_base64,
        'usuario': billete.usuario
    }
    
    # 4. Renderizar contenido del correo electrónico
    try:
        html_message = render_to_string('trenes/email_ticket.html', contexto)
    except:
        html_message = "<h1>Tu billete ha sido confirmado</h1>"
    plain_message = strip_tags(html_message)
    
    email = EmailMultiAlternatives(
        subject=f"Confirmación de Compra - Localizador: {billete.codigo_reserva}",
        body=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@trenes.com',
        to=[billete.usuario.email]
    )
    email.attach_alternative(html_message, "text/html")
    
    # Opcional: Adjuntar el archivo binario de la imagen QR como archivo adjunto directo
    email.attach(f"QR_{billete.codigo_reserva}.png", img_stream.getvalue(), "image/png")
    
    # 5. Envío efectivo del paquete de correo
    email.send()
