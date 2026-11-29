import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

from lab.media import load_attachments


def chunk(tag, data=b""):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def png(width=1, height=1, extra=b""):
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + extra + chunk(b"IDAT", zlib.compress(b"\x00\x80")) + chunk(b"IEND")


def segment(tag, payload):
    return bytes((255, tag)) + struct.pack(">H", len(payload) + 2) + payload


def jpeg():
    # JPEG grigio di un pixel. Le tabelle codificano un coefficiente DC nullo e fine blocco.
    table = b"\x01" + b"\x00" * 16
    return (b"\xff\xd8" + segment(0xDB, b"\x00" + b"\x01" * 64)
            + segment(0xC0, bytes([8, 0, 1, 0, 1, 1, 1, 17, 0]))
            + segment(0xC4, b"\x00" + table + b"\x10" + table)
            + segment(0xDA, bytes([1, 1, 0, 0, 63, 0])) + b"\x3f\xff\xd9")


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, data):
        path = self.root / name
        path.write_bytes(data)
        return path

    def test_formats_detected_from_content_and_hashes_verified(self):
        files = [self.put("dato.bin", png()), self.put("secondo.png", jpeg())]
        items = load_attachments([str(files[0]), files[1]])
        self.assertEqual([item["mime"] for item in items], ["image/png", "image/jpeg"])
        self.assertEqual([item["name"] for item in items], [f.name for f in files])
        for item, path in zip(items, files):
            self.assertEqual(item["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(item["data"], path.read_bytes())
            self.assertEqual((item["width"], item["height"], item["size"]), (1, 1, len(item["data"])))
        self.assertEqual(load_attachments([]), [])

    def test_truncation_animation_and_corrupt_inputs(self):
        corrupt = bytearray(png())
        corrupt[35] ^= 1
        bad = [b"", b"description", b"GIF89a", bytes(corrupt), png()[:-1], png() + b"x",
               png(extra=chunk(b"acTL", struct.pack(">II", 1, 1))), png(0, 1), png(8000, 8000),
               jpeg()[:-1], jpeg() + jpeg(), b"\xff\xd8\xff\xd9",
               b"\xff\xd8" + segment(0xE2, b"MPF\0") + jpeg()[2:]]
        for index, data in enumerate(bad):
            with self.subTest(index=index), self.assertRaises(ValueError):
                load_attachments([self.put("allegato", data)])

    def test_paths_are_local_regular_files_and_display_names_are_unique(self):
        image = self.put("a.png", png())
        folder = self.root / "altro"
        folder.mkdir()
        duplicate = folder / "A.PNG"
        duplicate.write_bytes(jpeg())
        for paths in [[self.root], [image, duplicate], [self.root / "assente"],
                      [r"\\server\cartella\foto.png"], ["https://example.com/a.png"], [image] * 5]:
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                load_attachments(paths)

    def test_individual_and_total_byte_limits(self):
        full_size = 4 * 1024 * 1024
        padding = full_size - len(png()) - 12
        data = png(extra=chunk(b"teSt", b"x" * padding))
        first = self.put("uno", data)
        second = self.put("due", data)
        self.assertEqual(len(load_attachments([first, second])), 2)
        with self.assertRaises(ValueError):
            load_attachments([first, second, self.put("tre", jpeg())])
        with self.assertRaises(ValueError):
            load_attachments([self.put("grande", data + b"x")])


if __name__ == "__main__":
    unittest.main()
