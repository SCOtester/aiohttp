import asyncio

import aiohttp


async def main():
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "http://127.0.0.1:8080/advertisements",
            json={
                "title": "Куплю велосипед",
                "description": "Спортивный, красивый, накачанный (это всё про велосипед)",
                "owner": "Тимофей",
            },
        ) as response:
            print("POST:", response.status)
            create_result = await response.json()
            print(create_result)

        advertisement_id = create_result["id"]

        async with session.get(
            f"http://127.0.0.1:8080/advertisements/{advertisement_id}"
        ) as response:
            print("GET:", response.status)
            print(await response.json())

        async with session.patch(
            f"http://127.0.0.1:8080/advertisements/{advertisement_id}",
            json={"title": "Продам велосипед дешево"},
        ) as response:
            print("PATCH:", response.status)
            print(await response.json())

        async with session.delete(
            f"http://127.0.0.1:8080/advertisements/{advertisement_id}"
        ) as response:
            print("DELETE:", response.status)
            print(await response.json())


asyncio.run(main())
