"""
Subida de archivos por FTPS explícito a la tarjeta SD de la Bambu (etapa 1 del
flujo del README). Credenciales: usuario 'bblp', contraseña = Código de Acceso LAN.

ftplib es bloqueante, así que corremos la subida en un thread con asyncio.to_thread
para no frenar el event loop mientras 50 impresoras están vivas.
"""
from __future__ import annotations

import asyncio
import ftplib
import ssl
from pathlib import Path

from ...domain.models import Printer


class ImplicitTLS(ftplib.FTP_TLS):
    """
    Bambu usa FTPS y suele requerir reutilizar la sesión TLS del canal de control
    en el canal de datos. Este override evita el típico error de handshake.
    """

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            session = self.sock.session
            conn = self.context.wrap_socket(
                conn, server_hostname=self.host, session=session
            )
        return conn, size


class FtpUploader:
    def __init__(self, ftp_port: int = 21):
        self._port = ftp_port

    async def upload(self, printer: Printer, local_file: Path) -> str:
        """Sube local_file a la raíz de la SD. Devuelve el nombre remoto."""
        if not local_file.exists():
            raise FileNotFoundError(f"No existe el archivo local: {local_file}")

        remote_name = local_file.name
        await asyncio.to_thread(self._upload_blocking, printer, local_file, remote_name)
        return remote_name

    def _upload_blocking(self, printer: Printer, local_file: Path, remote_name: str) -> None:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        ftp = ImplicitTLS(context=ctx)
        try:
            ftp.connect(host=printer.ip, port=self._port, timeout=30)
            ftp.auth()                       # TLS explícito obligatorio
            ftp.prot_p()                     # canal de datos cifrado
            ftp.login(user="bblp", passwd=printer.access_code)
            ftp.set_pasv(True)

            with local_file.open("rb") as fh:
                # Se sube a la raíz de la SD ('/'); las Bambu esperan .gcode.3mf ahí
                ftp.storbinary(f"STOR {remote_name}", fh)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
