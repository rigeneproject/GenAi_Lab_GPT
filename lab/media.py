"""Lettura locale di immagini statiche per i modelli multimodali.

Il controllo strutturale identifica formato e dimensioni, verifica lunghezze e
terminazione, controlla i CRC dei blocchi PNG e attraversa le scansioni JPEG.
La validazione completa del contenuto visivo richiede la decodifica dei pixel.
"""

import hashlib
import os
from pathlib import Path
import stat
import struct
import zlib


_FILE_LIMIT = 4 * 1024 * 1024
_TOTAL_LIMIT = 8 * 1024 * 1024
_PNG = b"\x89PNG\r\n\x1a\n"
_PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_JPEG_FRAMES = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def _dimensions(width, height):
    if not 1 <= width <= 16_384 or not 1 <= height <= 16_384 or width * height > 32_000_000:
        raise ValueError("Dimensioni immagine fuori limite (16.384 per lato, 32 megapixel)")
    return width, height


def _png_size(data):
    pos = len(_PNG)
    dimensions = None
    image_bytes = 0
    while pos + 12 <= len(data):
        size, tag = struct.unpack_from(">I4s", data, pos)
        start = pos + 8
        end = start + size
        if end + 4 > len(data):
            raise ValueError("Blocco PNG troncato")
        checksum = struct.unpack_from(">I", data, end)[0]
        if zlib.crc32(memoryview(data)[pos + 4:end]) != checksum:
            raise ValueError("CRC del blocco PNG errato")
        if tag == b"IHDR":
            if dimensions is not None or size != 13:
                raise ValueError("Intestazione PNG errata")
            width, height, depth, color, compression, filtering, interlace = struct.unpack_from(">IIBBBBB", data, start)
            if depth not in _PNG_DEPTHS.get(color, ()) or compression or filtering or interlace not in (0, 1):
                raise ValueError("Parametri PNG non validi")
            dimensions = _dimensions(width, height)
        elif dimensions is None:
            raise ValueError("Intestazione PNG mancante")
        elif tag in {b"acTL", b"fcTL", b"fdAT"}:
            raise ValueError("È richiesta un’immagine statica")
        elif tag == b"IDAT":
            image_bytes += size
        elif tag == b"IEND":
            if size or not image_bytes or end + 4 != len(data):
                raise ValueError("Chiusura o dati immagine PNG non validi")
            return dimensions
        pos = end + 4
    raise ValueError("Terminazione PNG mancante")


def _end_of_scan(data, pos):
    """Trova il marcatore seguente ai dati, ignorando stuffing e restart."""
    start = pos
    while True:
        marker = data.find(b"\xff", pos)
        if marker < 0:
            raise ValueError("Scansione JPEG troncata")
        pos = marker + 1
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            raise ValueError("Marcatore JPEG troncato")
        if data[pos] == 0 or 0xD0 <= data[pos] <= 0xD7:
            pos += 1
            continue
        if marker == start:
            raise ValueError("Scansione JPEG priva di dati")
        return marker


def _jpeg_size(data):
    pos = 2
    dimensions = None
    scanned = False
    while pos + 1 < len(data) and data[pos] == 0xFF:
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            break
        tag = data[pos]
        pos += 1
        if tag == 0xD9:
            if dimensions is None or not scanned or pos != len(data):
                raise ValueError("Chiusura JPEG non valida o immagini multiple")
            return dimensions
        if tag in (0, 0xD8) or 0xD0 <= tag <= 0xD7 or pos + 2 > len(data):
            break
        if tag == 1:
            continue
        size = struct.unpack_from(">H", data, pos)[0]
        start, end = pos + 2, pos + size
        if size < 2 or end > len(data):
            raise ValueError("Segmento JPEG troncato")
        if tag in _JPEG_FRAMES:
            if size < 8 or dimensions is not None:
                raise ValueError("Fotogramma JPEG mancante o multiplo")
            precision, height, width, count = struct.unpack_from(">BHHB", data, start)
            if not count or size != 8 + 3 * count or not 1 <= precision <= 16:
                raise ValueError("Intestazione fotogramma JPEG errata")
            dimensions = _dimensions(width, height)
        if tag == 0xE2 and data[start:start + 4] == b"MPF\0":
            raise ValueError("È richiesta un’immagine JPEG singola")
        if tag == 0xDA:
            if dimensions is None or size < 6 or not data[start] or size != 6 + 2 * data[start]:
                raise ValueError("Intestazione scansione JPEG errata")
            scanned = True
            pos = _end_of_scan(data, end)
        else:
            pos = end
    raise ValueError("Struttura o terminazione JPEG non valida")


def _local_file(value):
    if not isinstance(value, (str, Path)):
        raise ValueError("È richiesto un percorso locale")
    raw = str(value)
    if "://" in raw or raw.replace("\\", "/").startswith("//") or "\0" in raw:
        raise ValueError("È richiesto un file locale")
    path = Path(os.path.abspath(raw))
    if os.name == "nt":
        from ctypes import windll

        if path.drive.startswith("\\\\") or windll.kernel32.GetDriveTypeW(path.anchor) == 4:
            raise ValueError("Le unità di rete non sono ammesse")
    # Controllare gli antenati dall'alto evita di seguire collegamenti a condivisioni remote.
    for component in (*reversed(path.parents), path):
        info = component.lstat()
        redirected = os.name == "nt" and getattr(info, "st_reparse_tag", 0) in {
            stat.IO_REPARSE_TAG_SYMLINK, stat.IO_REPARSE_TAG_MOUNT_POINT}
        if stat.S_ISLNK(info.st_mode) or redirected:
            raise ValueError("È richiesto un percorso diretto a un file locale")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("È richiesto un file ordinario")
    return path


def load_attachments(paths: list[str | Path]) -> list[dict]:
    """Restituisce i byte, l'impronta SHA-256, il nome e le dimensioni di ogni immagine."""
    if not isinstance(paths, list) or len(paths) > 4:
        raise ValueError("Sono ammessi al massimo quattro allegati")
    attachments = []
    names = set()
    used = 0
    for value in paths:
        try:
            path = _local_file(value)
            if path.name.casefold() in names:
                raise ValueError("Assegnare a ogni immagine un nome distinto")
            names.add(path.name.casefold())
            limit = min(_FILE_LIMIT, _TOTAL_LIMIT - used)
            with path.open("rb") as stream:
                data = stream.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Limite immagini superato (4 MiB per file, 8 MiB totali)")
            if data.startswith(_PNG):
                mime, (width, height) = "image/png", _png_size(data)
            elif data.startswith(b"\xff\xd8"):
                mime, (width, height) = "image/jpeg", _jpeg_size(data)
            else:
                raise ValueError("Formato non riconosciuto. Sono ammessi PNG e JPEG statici")
            used += len(data)
            attachments.append({"name": path.name, "mime": mime, "data": data,
                                "sha256": hashlib.sha256(data).hexdigest(), "width": width,
                                "height": height, "size": len(data)})
        except OSError as exc:
            raise ValueError(f"Impossibile leggere l’allegato locale {value}") from exc
    return attachments
