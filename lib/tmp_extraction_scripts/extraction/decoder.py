import zlib

class BinaryDecoder:
    @staticmethod
    def get_stream(blob):
        """Retorna o stream de bytes descomprimido ou bruto."""
        if not blob: return b""
        if isinstance(blob, bytes) and blob.startswith(b'\x78\xda'):
            try:
                return zlib.decompress(blob)
            except:
                return blob
        return blob

    @staticmethod
    def decode_entities(text):
        """
        Trata entidades RTF/RVF a nível de caractere.
        Ex: \'f3 -> ó, \u1234? -> caractere unicode.
        """
        if not text: return ""

        def hex_repl(match):
            return bytes.fromhex(match.group(1)).decode('cp1252', errors='replace')

        def uni_repl(match):
            codepoint = int(match.group(1))
            if codepoint < 0: codepoint += 65536
            return chr(codepoint)

        # 1. Decodifica Hex escapes (\'hh)
        text = re.sub(r"\\\'([0-9a-fA-F]{2})", hex_repl, text)
        # 2. Decodifica Unicode escapes (\uNNNN?)
        text = re.sub(r"\\u(-?\d+)\??", uni_repl, text)
        
        return text
import re
