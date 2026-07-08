import functools
import inspect
import warnings


try:
    from warnings import deprecated as deprecated
except ImportError:
    def deprecated(message: str, *, category=DeprecationWarning, stacklevel: int = 1):
        """Backport of warnings.deprecated for older Python versions."""

        def decorator(obj):
            warn_message = f"{getattr(obj, '__qualname__', getattr(obj, '__name__', str(obj)))} is deprecated: {message}"

            if inspect.isclass(obj):
                original_init = obj.__init__

                @functools.wraps(original_init)
                def wrapped_init(self, *args, **kwargs):
                    warnings.warn(warn_message, category, stacklevel=stacklevel + 1)
                    return original_init(self, *args, **kwargs)

                obj.__init__ = wrapped_init
                obj.__deprecated__ = warn_message
                return obj

            @functools.wraps(obj)
            def wrapped(*args, **kwargs):
                warnings.warn(warn_message, category, stacklevel=stacklevel + 1)
                return obj(*args, **kwargs)

            wrapped.__deprecated__ = warn_message
            return wrapped

        return decorator


__all__ = ["deprecated"]