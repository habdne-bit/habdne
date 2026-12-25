"""A request body parsed so that its numbers keep their value.

Ref: Slice 8 plan (`docs/gate/SLICE_8_PLAN.md`) Q-C1 (a), decided in the
review of `5054bd0`; M15 (`docs/gate/evidence/SLICE8-NUMBER-PARSING-MEASUREMENTS.txt`).

FastAPI parses a body with `json.loads`, which turns every non-integer number
into a float: `1e400` becomes infinity, and `1e-400`, `1.0000000000000001`
and `0.99999999999999999` become integers. The contract's JSON Schema judges
the number the text denotes (Validation 6.1.1, 6.2.4), so a judge reading
those floats disagrees with it, in both directions (M15).

`parse_exact` reads the body's bytes instead:
- a non-integer number becomes a `decimal.Decimal`, exact for every decimal
  literal;
- an integer stays an `int`, and one beyond Python's default limit of 4300
  digits (`sys.int_max_str_digits`) becomes an exact `Decimal` rather than a
  refusal: the schema accepts it, so the parser does too;
- an exponent beyond the `decimal` module's limits (`1e99999999999999999999`)
  is refused `422` (Slice 8 step 6; until then it escaped as a `500`);
- `NaN`, `Infinity` and `-Infinity`, which Python accepts and JSON does not
  (RFC 8259 6), are refused.

**Every refusal is classified** (`BodyNotParsed`), never a general exception,
with the status FastAPI's own parsing gives the same body (measured on the
conversion route, M16): `400 VALIDATION_FAILED` for a body that is not UTF-8
(RFC 8259 8.1) or nests beyond the parser's recursion, `422
VALIDATION_FAILED` for one that is not JSON or carries a non-JSON constant.
`ExactJsonBody` raises them before the route's handler runs, so before any
command claims an idempotency key.

`validated` applies a route's own body model, the columns' storage bounds
included, to an exact body (the review of 5054bd0: a budget beyond
`BIGINT_MAX` is refused as not storable, a classified 422, before the key).

**Only a body declared JSON is parsed** (Slice 8 step 6): FastAPI's rule,
`application/json` or `application/*+json`. Any other, or none, is refused
`422` here, and an empty body is not JSON: also `422` here. FastAPI hands
both to the body model instead; this dependency has no model, so handing them
on would let a route that forgot `validated` accept them. The one visible
difference is for a caller who is not authenticated: `422`, as for malformed
JSON, where the model's refusal came after the `401`. Until step 6 any
`Content-Type` was parsed, so the conversion accepted `text/plain`.

**Used by** the conversion (`postExternalLeadsLeadIdConvert`, Slice 8 step
3), the first production route to parse its body exactly, and since step 6
(Q-C3) by `POST /requests`, `PATCH /requests/{id}`, `POST
/properties/{id}/offers` and `PATCH /offers/{id}`, and since step 7 (Q-C4) by
`POST /requests/{id}/criteria`. P2's tests drive a route built for them from
the real parts; step 3's drive the conversion, step 6's the four routes, step
7's the fifth.
"""
from __future__ import annotations

import decimal
import email.message
import json
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ValidationError


class BodyNotParsed(Exception):
    """A body refused at parsing: `status` 400 or 422, a fixed message that
    names no part of the body."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _integer(literal: str) -> int | decimal.Decimal:
    try:
        return int(literal)
    except ValueError:
        # Beyond sys.int_max_str_digits: kept exactly, not refused.
        return decimal.Decimal(literal)


def _fraction(literal: str) -> decimal.Decimal:
    try:
        return decimal.Decimal(literal)
    except decimal.InvalidOperation:
        # An exponent beyond the decimal module's own limits (`MAX_EMAX`, about
        # 10**18): valid JSON, but no number any column or schema bound here
        # could use. Classified, not a general exception (Slice 8 step 6).
        raise BodyNotParsed(422, "a number's exponent is too large to be parsed") from None


def _constant(name: str) -> Any:
    raise BodyNotParsed(422, "a non-finite number is not JSON")


def parse_exact(raw: bytes) -> Any:
    """The JSON value `raw` denotes, its numbers exact; or `BodyNotParsed`."""
    try:
        text_ = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise BodyNotParsed(400, "the body is not UTF-8") from None
    try:
        return json.loads(text_, parse_float=_fraction, parse_int=_integer,
                          parse_constant=_constant)
    except BodyNotParsed:
        raise
    except RecursionError:
        raise BodyNotParsed(400, "the body nests too deeply to be parsed") from None
    except ValueError:  # json.JSONDecodeError is a ValueError
        raise BodyNotParsed(422, "the body is not JSON") from None


def declared_json(content_type: str | None) -> bool:
    """FastAPI's rule (`fastapi.routing`, `strict_content_type` True by
    default): a body is parsed as JSON only under `application/json` or an
    `application/*+json` type; without a `Content-Type` it is not."""
    if not content_type:
        return False
    message = email.message.Message()
    message["content-type"] = content_type
    if message.get_content_maintype() != "application":
        return False
    subtype = message.get_content_subtype()
    return subtype == "json" or subtype.endswith("+json")


async def exact_json_body(request: Request) -> Any:
    """The request's body by `parse_exact`; a refusal is answered as FastAPI
    answers the same body: 400 as an `HTTPException`, 422 as a
    `RequestValidationError`, each a `VALIDATION_FAILED` problem."""
    raw = await request.body()
    try:
        if not declared_json(request.headers.get("content-type")):
            raise BodyNotParsed(422, "the body is not declared JSON")
        return parse_exact(raw)
    except BodyNotParsed as refused:
        if refused.status == 400:
            raise HTTPException(status_code=400, detail="VALIDATION_FAILED") from None
        raise RequestValidationError([{"type": "json_invalid", "loc": ("body",),
                                       "msg": refused.message}]) from None


ExactJsonBody = Annotated[Any, Depends(exact_json_body)]


def validated(model: type[BaseModel], value: Any, at: tuple = ()) -> BaseModel:
    """`value`, an exact body, validated by a route's own body model, with the
    model's storage bounds (`json_types`: `le=BIGINT_MAX` and the like, decision
    F-3). A refusal is the `RequestValidationError` FastAPI raises for a body
    model: `422 VALIDATION_FAILED`, the fields named, no value echoed. A route
    calls it before the command, so before any idempotency key is claimed.

    The schema's verdict and the column's are distinct (review of 5054bd0): a
    budget above `BIGINT_MAX` is an `integer` the contract accepts, and is
    refused here as not storable, not as invalid JSON Schema.

    `at` is where `value` sits in the body (`("payload",)` for a nested
    object validated by its own model): each error is located under it."""
    try:
        return model.model_validate(value)
    except ValidationError as refused:
        raise RequestValidationError([
            {**error, "loc": ("body", *at, *error.get("loc", ()))}
            for error in refused.errors(include_input=False, include_url=False)
        ]) from None
