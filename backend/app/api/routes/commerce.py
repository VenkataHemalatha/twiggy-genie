from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.dependencies import CurrentUserId, DatabaseSession
from app.schemas.commerce import AddItem, Approval, Cancellation, CartSettings, Quantity
from app.schemas.commerce_responses import (
    CartResponse,
    ConfirmResponse,
    DishResponse,
    OrderResponse,
    OrderSummary,
    PreviewResponse,
    RestaurantResponse,
)
from app.services import commerce_service as c
from app.services.safety_policy import restaurant_projection

router = APIRouter(tags=["Commerce"])


@router.get("/restaurants", response_model=list[RestaurantResponse])
def restaurants(
    s: DatabaseSession,
    uid: CurrentUserId,
    q: str = "",
    cuisine: str = "",
    min_rating: float = Query(0, ge=0, le=5),
    price_band: Annotated[int | None, Query(ge=1, le=4)] = None,
    open_only: bool = True,
    max_eta: Annotated[int | None, Query(gt=0)] = None,
    max_price: Annotated[Decimal | None, Query(gt=0)] = None,
):
    p = c.profile(s, uid)
    a = c.address(s, uid)
    result = []
    for r in c.rows(
        s,
        select(c.R)
        .where(c.R.c.city == p["city"], c.R.c.rating >= min_rating)
        .order_by(c.R.c.rating.desc(), c.R.c.id),
    ):
        if (
            (open_only and not r["is_open"])
            or (cuisine and cuisine.lower() != r["cuisine"].lower())
            or (price_band and price_band != r["price_band"])
            or (q and q.lower() not in r["name"].lower())
        ):
            continue
        ds = menu_items(s, p, r["id"], max_price=max_price)
        if not ds:
            continue
        r.pop("description", None)
        r["eta_minutes"] = (
            c.eta(r, a, min(d["prep_minutes"] for d in ds))
            if a and a["city"] == r["city"]
            else None
        )
        if max_eta and (r["eta_minutes"] is None or r["eta_minutes"] > max_eta):
            continue
        result.append(restaurant_projection(r))
    return result


def menu_items(s, p, rid=None, q="", max_price=None, veg_type=None):
    stmt = (
        select(c.D.c.id)
        .where(c.D.c.is_available.is_(True))
        .join(c.R, c.R.c.id == c.D.c.restaurant_id)
        .where(c.R.c.city == p["city"])
    )
    if rid:
        stmt = stmt.where(c.D.c.restaurant_id == rid)
    else:
        stmt = stmt.where(c.R.c.is_open.is_(True))
    if q:
        stmt = stmt.where(c.D.c.name.ilike("%" + q + "%"))
    if max_price is not None:
        stmt = stmt.where(c.D.c.price <= max_price)
    if veg_type:
        stmt = stmt.where(c.D.c.veg_type == veg_type)
    return [
        d
        for did in s.scalars(stmt.order_by(c.D.c.price, c.D.c.id))
        if (d := c.dish(s, did, p))["eligible"]
    ]


@router.get("/restaurants/{rid}", response_model=RestaurantResponse)
def restaurant(rid: str, s: DatabaseSession, uid: CurrentUserId):
    return c.restaurant(s, rid)


@router.get("/restaurants/{rid}/menu", response_model=list[DishResponse])
def menu(
    rid: str,
    s: DatabaseSession,
    uid: CurrentUserId,
    q: str = "",
    max_price: Annotated[Decimal | None, Query(gt=0)] = None,
    veg_type: str | None = None,
):
    c.restaurant(s, rid)
    return menu_items(s, c.profile(s, uid), rid, q, max_price, veg_type)


@router.get("/dishes", response_model=list[DishResponse])
def dishes(
    s: DatabaseSession,
    uid: CurrentUserId,
    q: str = "",
    max_price: Annotated[Decimal | None, Query(gt=0)] = None,
    veg_type: str | None = None,
):
    return menu_items(s, c.profile(s, uid), q=q, max_price=max_price, veg_type=veg_type)


@router.get("/dishes/{did}", response_model=DishResponse)
def dish(did: str, s: DatabaseSession, uid: CurrentUserId):
    return c.dish(s, did, c.profile(s, uid))


@router.get("/cart", response_model=CartResponse)
def cart(s: DatabaseSession, uid: CurrentUserId):
    return c.cart_view(s, uid)


@router.post("/cart/items", response_model=CartResponse)
def add(body: AddItem, s: DatabaseSession, uid: CurrentUserId):
    return c.mutate(s, uid, "add", body)


@router.patch("/cart/items/{iid}", response_model=CartResponse)
def quantity(iid: UUID, body: Quantity, s: DatabaseSession, uid: CurrentUserId):
    return c.mutate(s, uid, "quantity", body, iid)


@router.delete("/cart/items/{iid}", response_model=CartResponse)
def remove(iid: UUID, s: DatabaseSession, uid: CurrentUserId):
    return c.mutate(s, uid, "remove", item_id=iid)


@router.delete("/cart", response_model=CartResponse)
def clear(s: DatabaseSession, uid: CurrentUserId):
    return c.mutate(s, uid, "clear")


@router.patch("/cart", response_model=CartResponse)
def settings(body: CartSettings, s: DatabaseSession, uid: CurrentUserId):
    return c.mutate(s, uid, "settings", body)


@router.post("/orders/preview", response_model=PreviewResponse)
def preview(s: DatabaseSession, uid: CurrentUserId):
    return c.preview(s, uid)


@router.post("/orders/confirm", response_model=ConfirmResponse)
def confirm(body: Approval, s: DatabaseSession, uid: CurrentUserId):
    if not body.approved:
        c.fail("Explicit approval required", 400)
    return c.confirm(s, uid, body.confirmation_id)


@router.post("/orders", response_model=OrderResponse)
def place(body: Approval, s: DatabaseSession, uid: CurrentUserId):
    if not body.approved:
        c.fail("Explicit approval required", 400)
    return c.place(s, uid, body.confirmation_id)


@router.get("/orders", response_model=list[OrderSummary])
def orders(
    s: DatabaseSession,
    uid: CurrentUserId,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return c.rows(
        s,
        select(c.O)
        .where(c.O.c.user_id == uid)
        .order_by(c.O.c.placed_at.desc())
        .limit(limit)
        .offset(offset),
    )


@router.get("/orders/{oid}", response_model=OrderResponse)
def track(oid: UUID, s: DatabaseSession, uid: CurrentUserId):
    return c.order_view(s, uid, oid)


@router.post("/orders/{oid}/cancel", response_model=OrderResponse)
def cancel(oid: UUID, body: Cancellation, s: DatabaseSession, uid: CurrentUserId):
    return c.cancel(s, uid, oid, body.reason)
