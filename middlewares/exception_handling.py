from pydantic import ValidationError

from globals.rest_helper.response import failResponse
from globals.rest_helper.status import STATUS_CODE


class TierException(Exception):
    pass


def custom_exception_handler(request, exc):

    if "missing" in str(exc).lower():
        return failResponse(
            STATUS_CODE.OK, f'{exc.errors()[0]["loc"][1]} is required', details=str(exc)
        )
    if "input should" in str(exc).lower() or "value error" in str(exc).lower():
        return failResponse(
            STATUS_CODE.OK, f'{exc.errors()[0]["msg"]}', details=str(exc)
        )
    else:
        return failResponse(STATUS_CODE.OK, str(exc).lower())


def custom_exception_handler_http(request, exc):
    print(exc.detail)
    if "unauthorized" in str(exc.detail).lower():
        return failResponse(STATUS_CODE.UNAUTHORIZED, exc.detail["message"])
    else:
        return failResponse(STATUS_CODE.UNACCESSABLE, "Server error")


def custom_exception_handler_global(request, exc):

    return failResponse(STATUS_CODE.SERVER_ERROR, str(exc))
