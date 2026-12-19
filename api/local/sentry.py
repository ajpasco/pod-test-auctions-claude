"""Stands in for Sentry: takes each report and drops it, so no page shows a failed request."""

from fastapi import APIRouter, Response

router = APIRouter()

ANY_PAGE = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}


@router.api_route("/sentry/api/{project}/envelope/", methods=["POST", "OPTIONS"])
async def take(project: int) -> Response:
    return Response("{}", media_type="application/json", headers=ANY_PAGE)
