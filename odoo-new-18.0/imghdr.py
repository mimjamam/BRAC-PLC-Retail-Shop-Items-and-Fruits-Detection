"""
Compatibility shim for imghdr module (removed in Python 3.13)
This provides basic functionality for Odoo compatibility.
"""

import struct
import io

def what(file, h=None):
    """Detect image format from file or header bytes"""
    if h is None:
        if hasattr(file, 'read'):
            h = file.read(32)
            file.seek(0)
        else:
            with open(file, 'rb') as f:
                h = f.read(32)
    
    if not h:
        return None
    
    # JPEG
    if h[:3] == b'\xff\xd8\xff':
        return 'jpeg'
    
    # PNG
    if h[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'
    
    # GIF
    if h[:6] in (b'GIF87a', b'GIF89a'):
        return 'gif'
    
    # BMP
    if h[:2] == b'BM':
        return 'bmp'
    
    # TIFF
    if h[:4] in (b'II*\x00', b'MM\x00*'):
        return 'tiff'
    
    # WebP
    if h[:4] == b'RIFF' and h[8:12] == b'WEBP':
        return 'webp'
    
    return None

# Legacy test functions for compatibility
def test_jpeg(h, f):
    return h[:3] == b'\xff\xd8\xff'

def test_png(h, f):
    return h[:8] == b'\x89PNG\r\n\x1a\n'

def test_gif(h, f):
    return h[:6] in (b'GIF87a', b'GIF89a')

def test_bmp(h, f):
    return h[:2] == b'BM'

def test_tiff(h, f):
    return h[:4] in (b'II*\x00', b'MM\x00*')

def test_webp(h, f):
    return h[:4] == b'RIFF' and h[8:12] == b'WEBP'