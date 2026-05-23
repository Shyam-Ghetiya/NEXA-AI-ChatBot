import asyncio
import httpx
import json

async def test_stream():
    payload = {"message": "add one expense category teenager,$600", "thread_id": ""}
    async with httpx.AsyncClient() as client:
        async with client.stream('POST', 'http://localhost:8000/stream_chat', json=payload) as response:
            async for line in response.aiter_lines():
                if line:
                    print(line)

asyncio.run(test_stream())
