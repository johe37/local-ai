# Python Decorators

Decorators are functions that modify or enhance other functions or classes without permanently changing them. They are a powerful feature for code reuse and maintaining clean separation of concerns.

## Basic Decorator

A decorator is a function that takes another function as input and returns a new function that wraps the original:

```python
def my_decorator(func):
    def wrapper(*args, **kwargs):
        print("Something before the function")
        result = func(*args, **kwargs)
        print("Something after the function")
        return result
    return wrapper

@my_decorator
def say_hello(name):
    print(f"Hello {name}")

say_hello("Alice")
# Output:
# Something before the function
# Hello Alice
# Something after the function
```

## Common Use Cases

### Logging Decorator
```python
def log_decorator(func):
    def wrapper(*args, **kwargs):
        print(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        return func(*args, **kwargs)
    return wrapper
```

### Timing Decorator
```python
import time

def timer_decorator(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f"{func.__name__} took {end - start:.4f} seconds")
        return result
    return wrapper
```

### Authentication Decorator
```python
def require_auth(func):
    def wrapper(*args, **kwargs):
        if not is_authenticated():
            raise PermissionError("User not authenticated")
        return func(*args, **kwargs)
    return wrapper
```

## Parameterized Decorators

Decorators can accept parameters:

```python
def repeat_decorator(times):
    def decorator(func):
        def wrapper(*args, **kwargs):
            for _ in range(times):
                func(*args, **kwargs)
        return wrapper
    return decorator

@repeat_decorator(times=3)
def greet():
    print("Hello!")
```

## Preserving Function Metadata

Use `functools.wraps` to preserve the original function's metadata:

```python
from functools import wraps

def my_decorator(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper
```

## Class Decorators

Decorators can also be applied to classes:

```python
def add_repr(cls):
    def __repr__(self):
        return f"{cls.__name__}(...)"
    cls.__repr__ = __repr__
    return cls

@add_repr
class Person:
    def __init__(self, name):
        self.name = name
```
