"""Whether this copy came from the Microsoft Store. That one is updated and signed by the Store, and Windows knows it by another name."""
import os, sys
def _ask(name):
    try:
        import ctypes
        n = ctypes.c_uint32(0); f = getattr(ctypes.windll.kernel32, name); f(ctypes.byref(n), None)
        if not n.value: return ''
        b = ctypes.create_unicode_buffer(n.value); return b.value if f(ctypes.byref(n), b) == 0 else ''
    except (OSError, AttributeError): return ''
PACKAGE = os.environ.get('RECIPEBOX_STORE') or (_ask('GetCurrentPackageFullName') if sys.platform == 'win32' else '')
ALARMS = _ask('GetCurrentApplicationUserModelId') if PACKAGE and sys.platform == 'win32' else ''
