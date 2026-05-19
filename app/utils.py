from __future__ import annotations

import sys
import traceback
from functools import wraps
from typing import Callable, Any


def safe_execute(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            print(f"Error in {func.__name__}: {e}")
            traceback.print_exc()
            return None
    return wrapper


def ensure_exit(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            func(*args, **kwargs)
        except Exception as e:
            print(f"Error during exit: {e}")
            traceback.print_exc()
        finally:
            sys.exit(0)
    return wrapper
