from fastapi import APIRouter

router = APIRouter()


@router.get("/", summary="Service health probe")
async def healthcheck() -> dict[str, str]:
    return {"status": "healthy"}
