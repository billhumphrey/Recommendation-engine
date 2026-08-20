"""
Single shared slowapi Limiter instance. Defined separately from main.py so
routers can import and apply @limiter.limit(...) to individual endpoints
without a circular import on the FastAPI app object.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
