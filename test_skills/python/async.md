# Python Async/Await

Async/await is Python's native approach to writing asynchronous code. It allows you to write concurrent code that looks synchronous.

## Basics

### Coroutines
A coroutine is a function defined with `async def`. It returns a coroutine object when called and doesn't execute immediately:

```python
async def fetch_data():
    # This doesn't execute immediately
    return "data"

# Call it - returns a coroutine object
coro = fetch_data()

# Run it with asyncio.run()
import asyncio
result = asyncio.run(fetch_data())
```

### Await
The `await` keyword pauses execution until a coroutine completes:

```python
async def main():
    result = await fetch_data()  # Wait for fetch_data to complete
    print(result)

asyncio.run(main())
```

## Running Multiple Coroutines

### gather() - Wait for all tasks
```python
async def main():
    results = await asyncio.gather(
        fetch_data(1),
        fetch_data(2),
        fetch_data(3)
    )
    return results

# All three tasks run concurrently
asyncio.run(main())
```

### create_task() - Create background tasks
```python
async def main():
    task = asyncio.create_task(fetch_data())
    # Do other work...
    result = await task
    return result
```

## Common Patterns

### Timeout
```python
import asyncio

async def main():
    try:
        result = await asyncio.wait_for(
            fetch_data(),
            timeout=5.0
        )
    except asyncio.TimeoutError:
        print("Operation timed out")
```

### Retry Logic
```python
async def fetch_with_retry(max_retries=3):
    for attempt in range(max_retries):
        try:
            return await fetch_data()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2 ** attempt)  # Exponential backoff
```

### Event Loop
The event loop is the core of async execution. It manages all coroutines and I/O operations:

```python
loop = asyncio.get_event_loop()
result = loop.run_until_complete(main())

# Modern approach
result = asyncio.run(main())
```

## Async Context Managers

```python
class AsyncResource:
    async def __aenter__(self):
        print("Acquiring resource")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        print("Releasing resource")

async def main():
    async with AsyncResource() as res:
        print("Using resource")
```

## Performance Considerations

- Async is great for I/O-bound operations (network, file I/O)
- Use `asyncio.gather()` to run multiple operations concurrently
- Don't mix blocking operations (sleep, time.sleep) with async code - use asyncio.sleep()
- Be careful with thread safety - async isn't multi-threaded by default
