import json

from aiohttp import web
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from db import Advertisement, Session, close_orm, init_orm

app = web.Application()


async def orm_context(app: web.Application):
    print("START")
    await init_orm()
    yield
    await close_orm()
    print("STOP")


@web.middleware
async def session_middleware(request: web.Request, handler):
    async with Session() as session:
        request.session = session
        response = await handler(request)
        return response


app.cleanup_ctx.append(orm_context)
app.middlewares.append(session_middleware)


def get_http_error(error_cls, message: str | dict | list):
    err_msg = {"error": message}
    err_msg = json.dumps(err_msg, ensure_ascii=False)
    err = error_cls(text=err_msg, content_type="application/json")
    return err


async def get_json(request: web.Request):
    try:
        json_data = await request.json()
    except Exception:
        raise get_http_error(web.HTTPBadRequest, message="invalid json")

    if not isinstance(json_data, dict):
        raise get_http_error(web.HTTPBadRequest, message="json must be object")

    return json_data


def validate_create_data(json_data: dict):
    required_fields = ("title", "description", "owner")

    for field in required_fields:
        if field not in json_data:
            raise get_http_error(
                web.HTTPBadRequest,
                message=f"{field} is required",
            )

        if not isinstance(json_data[field], str) or not json_data[field].strip():
            raise get_http_error(
                web.HTTPBadRequest,
                message=f"{field} must be non-empty string",
            )


def validate_patch_data(json_data: dict):
    if not json_data:
        raise get_http_error(web.HTTPBadRequest, message="empty request body")

    allowed_fields = {"title", "description", "owner"}

    for field, value in json_data.items():
        if field not in allowed_fields:
            raise get_http_error(
                web.HTTPBadRequest,
                message=f"{field} cannot be updated",
            )

        if not isinstance(value, str) or not value.strip():
            raise get_http_error(
                web.HTTPBadRequest,
                message=f"{field} must be non-empty string",
            )


async def add_advertisement(advertisement: Advertisement, session: AsyncSession):
    session.add(advertisement)
    try:
        await session.commit()
        await session.refresh(advertisement)
    except IntegrityError:
        await session.rollback()
        raise get_http_error(web.HTTPConflict, message="database conflict")


class AdvertisementView(web.View):

    @property
    def session(self) -> AsyncSession:
        return self.request.session

    @property
    def advertisement_id(self) -> int:
        return int(self.request.match_info["advertisement_id"])

    async def get_advertisement(self):
        advertisement = await self.session.get(Advertisement, self.advertisement_id)
        if advertisement is None:
            error = get_http_error(
                web.HTTPNotFound,
                message="advertisement not found",
            )
            raise error
        return advertisement

    async def get(self):
        advertisement = await self.get_advertisement()
        return web.json_response(advertisement.dict)

    async def post(self):
        json_data = await get_json(self.request)
        validate_create_data(json_data)

        advertisement = Advertisement(
            title=json_data["title"],
            description=json_data["description"],
            owner=json_data["owner"],
        )

        await add_advertisement(advertisement, self.session)
        return web.json_response(advertisement.id_dict, status=201)

    async def patch(self):
        json_data = await get_json(self.request)
        validate_patch_data(json_data)

        advertisement = await self.get_advertisement()

        if "title" in json_data:
            advertisement.title = json_data["title"]

        if "description" in json_data:
            advertisement.description = json_data["description"]

        if "owner" in json_data:
            advertisement.owner = json_data["owner"]

        await add_advertisement(advertisement, self.session)
        return web.json_response(advertisement.dict)

    async def delete(self):
        advertisement = await self.get_advertisement()
        await self.session.delete(advertisement)
        await self.session.commit()
        return web.json_response({"status": "deleted"})


app.add_routes(
    [
        web.post("/advertisements", AdvertisementView),
        web.get(r"/advertisements/{advertisement_id:d+}", AdvertisementView),
        web.patch(r"/advertisements/{advertisement_id:d+}", AdvertisementView),
        web.delete(r"/advertisements/{advertisement_id:d+}", AdvertisementView),
    ]
)


if __name__ == "__main__":
    web.run_app(app)
