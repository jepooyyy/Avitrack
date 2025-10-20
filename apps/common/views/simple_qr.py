from django.shortcuts import render
from django.http import JsonResponse
from django.views import View
from django.conf import settings
import socket
import qrcode
import base64
from io import BytesIO


class SimpleQRCodeView(View):
    """
    Displays a QR code for the current server URL, making it easy for mobile devices to connect.
    """
    template_name = 'simple_qr_code.html'

    def get_local_ip(self):
        """Get the current local IP address"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                local_ip = s.getsockname()[0]
                return local_ip
        except Exception:
            return "127.0.0.1"

    def get(self, request, *args, **kwargs):
        current_ip = self.get_local_ip()
        port = getattr(settings, 'PORT', 8000)
        server_url = f"http://{current_ip}:{port}"
        connect_url = f"http://{current_ip}:{port}/connect/"

        # Generate QR code for the connect_url
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(connect_url)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        
        # Save QR code to a BytesIO object
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()

        context = {
            'server_url': server_url,
            'connect_url': connect_url,
            'qr_code_base64': qr_code_base64,
            'current_ip': current_ip,
            'port': port,
        }
        return render(request, self.template_name, context)


class ServerStatusView(View):
    """
    Provides JSON information about the server's current status and connection details.
    """
    def get_local_ip(self):
        """Get the current local IP address"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                local_ip = s.getsockname()[0]
                return local_ip
        except Exception:
            return "127.0.0.1"

    def get(self, request, *args, **kwargs):
        current_ip = self.get_local_ip()
        port = getattr(settings, 'PORT', 8000)
        
        data = {
            "status": "online",
            "server_url": f"http://{current_ip}:{port}",
            "current_ip": current_ip,
            "port": port,
            "message": "AVICAST server is running"
        }
        return JsonResponse(data)
