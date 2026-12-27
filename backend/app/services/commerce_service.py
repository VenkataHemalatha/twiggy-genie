"""Shared commerce operations. Mutations serialize on the account row."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from math import asin, ceil, cos, radians, sin, sqrt
from uuid import uuid4

from fastapi.encoders import jsonable_encoder
from sqlalchemy import delete, func, insert, select, update

from app.core.config import get_settings
from app.core.database import Base
from app.services.safety_policy import (
    compatible,
    dish_projection,
    reject,
    require_dish,
    restaurant_projection,
)
from app.services.user_service import invalidate_confirmations, lock_user

T = Base.metadata.tables
R, D, C, I, P, A, F, O, L, E = (
    T[n]
    for n in (
        "restaurants",
        "dishes",
        "carts",
        "cart_items",
        "user_profiles",
        "addresses",
        "order_confirmations",
        "orders",
        "order_items",
        "order_events",
    )
)


def fail(message, status=409):
    reject(message, status)


def one(s, query):
    row = s.execute(query).mappings().one_or_none()
    return dict(row) if row is not None else None


def rows(s, query):
    return [dict(r) for r in s.execute(query).mappings()]


def profile(s, uid):
    p = one(s, select(P).where(P.c.user_id == uid))
    if not p:
        fail("Profile not found", 404)
    a, u = T["allergens"], T["user_allergens"]
    p["allergens"] = sorted(
        s.scalars(
            select(a.c.code)
            .join(u, u.c.allergen_id == a.c.id)
            .where(u.c.user_id == uid)
        )
    )
    return p


def eligible(diet, veg, jain, restricted, declared):
    return compatible(diet, veg, jain, restricted, declared)


def eta(r, a, prep):
    x, y = radians(float(r["latitude"])), radians(float(a["latitude"]))
    z = radians(float(a["longitude"]) - float(r["longitude"]))
    h = sin((y - x) / 2) ** 2 + cos(x) * cos(y) * sin(z / 2) ** 2
    return prep + ceil(6371 * 2 * asin(sqrt(min(1, max(0, h)))) * 3)


def address(s, uid, aid=None):
    q = select(A).where(A.c.user_id == uid, A.c.is_active.is_(True))
    return one(s, q.where(A.c.id == aid) if aid else q.where(A.c.is_default.is_(True)))


def dish(s, did, p):
    d = one(s, select(D).where(D.c.id == did))
    if not d:
        fail("Dish not found", 404)
    a, da = T["allergens"], T["dish_allergens"]
    d["allergens"] = sorted(
        s.scalars(
            select(a.c.code)
            .join(da, da.c.allergen_id == a.c.id)
            .where(da.c.dish_id == did)
        )
    )
    d["eligible"] = eligible(
        p["diet"], d["veg_type"], d["jain_friendly"], p["allergens"], d["allergens"]
    )
    return dish_projection(d)


def restaurant(s, rid):
    r = one(s, select(R).where(R.c.id == rid))
    if not r:
        fail("Restaurant not found", 404)
    r.pop("description", None)
    return restaurant_projection(r)


def active(s, uid, create=False):
    c = one(s, select(C).where(C.c.user_id == uid, C.c.status == "active"))
    if c is None and create:
        c = one(s, insert(C).values(id=uuid4(), user_id=uid).returning(C))
    return c


def cart_view(s, uid, c=None, validate=False):
    p = profile(s, uid)
    c = c or active(s, uid)
    items = []
    total = Decimal("0.00")
    a = address(s, uid, c["address_id"] if c else None)
    r = restaurant(s, c["restaurant_id"]) if c and c["restaurant_id"] else None
    if c:
        for i in rows(s, select(I).where(I.c.cart_id == c["id"]).order_by(I.c.dish_id)):
            d = dish(s, i["dish_id"], p)
            if validate:
                require_dish(p, d)
            if validate and (not d["eligible"] or not d["is_available"]):
                fail("Dish violates preferences or is unavailable")
            line = d["price"] * i["quantity"]
            total += line
            items.append(
                {
                    "id": i["id"],
                    "dish_id": d["id"],
                    "dish_name": d["name"],
                    "quantity": i["quantity"],
                    "unit_price": d["price"],
                    "line_total": line,
                    "veg_type": d["veg_type"],
                    "jain_friendly": d["jain_friendly"],
                    "allergen_snapshot": d["allergens"],
                    "prep_minutes": d["prep_minutes"],
                    "eligible": d["eligible"] and d["is_available"],
                }
            )
    if validate:
        if not items or not r or not r["is_open"]:
            fail("Cart empty or restaurant closed")
        if not a or a["city"] != r["city"] or p["city"] != r["city"]:
            fail("Select an active delivery address in the restaurant city")
        if c["budget_limit"] is not None and total > c["budget_limit"]:
            fail("Explicit budget exceeded")
    return {
        "id": c["id"] if c else None,
        "restaurant_id": r["id"] if r else None,
        "items": items,
        "total_amount": total,
        "subtotal": total,
        "delivery_fee": Decimal("0.00"),
        "currency": "INR",
        "budget_limit": c["budget_limit"] if c else None,
        "default_budget": p["default_budget"],
        "address": a,
        "eta_minutes": eta(r, a, max(i["prep_minutes"] for i in items))
        if r and a and items
        else None,
    }


def touch(s, uid, c, **values):
    s.execute(
        update(C).where(C.c.id == c["id"]).values(version=C.c.version + 1, **values)
    )
    invalidate_confirmations(s, uid)


def mutate(s, uid, action, payload=None, item_id=None):
    lock_user(s, uid)
    c = active(s, uid, True)
    if action == "add":
        p = profile(s, uid)
        d = dish(s, payload.dish_id, p)
        r = restaurant(s, d["restaurant_id"])
        require_dish(p, d)
        if (
            not d["eligible"]
            or not d["is_available"]
            or not r["is_open"]
            or r["city"] != p["city"]
        ):
            fail("Dish is not eligible or restaurant unavailable")
        if c["restaurant_id"] not in (None, r["id"]):
            fail("Clear cart before switching restaurants")
        s.execute(update(C).where(C.c.id == c["id"]).values(restaurant_id=r["id"]))
        i = one(s, select(I).where(I.c.cart_id == c["id"], I.c.dish_id == d["id"]))
        qty = payload.quantity + (i["quantity"] if i else 0)
        if qty > 100:
            fail("Maximum quantity is 100")
        if i:
            s.execute(update(I).where(I.c.id == i["id"]).values(quantity=qty))
        else:
            s.execute(
                insert(I).values(
                    id=uuid4(),
                    cart_id=c["id"],
                    restaurant_id=r["id"],
                    dish_id=d["id"],
                    quantity=qty,
                )
            )
    elif action in ("quantity", "remove"):
        i = one(s, select(I).where(I.c.cart_id == c["id"], I.c.id == item_id))
        if not i:
            fail("Cart item not found", 404)
        if action == "remove":
            s.execute(delete(I).where(I.c.id == item_id))
        else:
            d = dish(s, i["dish_id"], profile(s, uid))
            if payload.quantity > i["quantity"]:
                require_dish(profile(s, uid), d)
            if payload.quantity > i["quantity"] and (
                not d["eligible"]
                or not d["is_available"]
                or not restaurant(s, d["restaurant_id"])["is_open"]
            ):
                fail("Dish unavailable or incompatible")
            s.execute(
                update(I).where(I.c.id == item_id).values(quantity=payload.quantity)
            )
    elif action == "clear":
        s.execute(delete(I).where(I.c.cart_id == c["id"]))
    elif action == "settings":
        values = payload.model_dump(exclude_unset=True)
        if values.get("address_id") and not address(s, uid, values["address_id"]):
            fail("Address not found", 404)
        if values:
            s.execute(update(C).where(C.c.id == c["id"]).values(**values))
    if not s.scalar(select(func.count()).select_from(I).where(I.c.cart_id == c["id"])):
        s.execute(update(C).where(C.c.id == c["id"]).values(restaurant_id=None))
    touch(s, uid, c)
    v = cart_view(s, uid)
    if (
        action in ("add", "quantity", "settings")
        and v["budget_limit"] is not None
        and v["total_amount"] > v["budget_limit"]
    ):
        fail("Explicit budget exceeded")
    s.commit()
    return v


def snapshot(s, uid, c):
    v = cart_view(s, uid, c, True)
    p = profile(s, uid)
    return v, p, jsonable_encoder(v)


def preview(s, uid):
    lock_user(s, uid)
    c = active(s, uid)
    if not c:
        fail("Cart empty")
    v, p, snap = snapshot(s, uid, c)
    a = v["address"]
    now = datetime.now(UTC)
    invalidate_confirmations(s, uid)
    f = one(
        s,
        insert(F)
        .values(
            id=uuid4(),
            user_id=uid,
            cart_id=c["id"],
            cart_version=c["version"],
            profile_version=p["version"],
            address_id=a["id"],
            address_version=a["version"],
            cart_snapshot=snap,
            subtotal=v["subtotal"],
            delivery_fee=v["delivery_fee"],
            total_amount=v["total_amount"],
            eta_minutes=v["eta_minutes"],
            requires_reconfirmation=v["total_amount"] > 2000,
            created_at=now,
            expires_at=now
            + timedelta(seconds=get_settings().order_confirmation_ttl_seconds),
        )
        .returning(F),
    )
    s.commit()
    return f


def checked(s, uid, fid):
    f = one(s, select(F).where(F.c.id == fid, F.c.user_id == uid).with_for_update())
    if not f:
        fail("Confirmation not found", 404)
    now = datetime.now(UTC)
    if f["status"] != "pending" or f["expires_at"] <= now:
        fail("Confirmation expired or invalid")
    c = active(s, uid)
    if not c or c["id"] != f["cart_id"] or c["version"] != f["cart_version"]:
        fail("Cart changed")
    v, p, snap = snapshot(s, uid, c)
    if (
        v["address"]["id"] != f["address_id"]
        or v["address"]["version"] != f["address_version"]
    ):
        reject("Preview changed; request a new preview")
    if p["version"] != f["profile_version"] or snap != f["cart_snapshot"]:
        fail("Preview changed; request a new preview")
    return f, c, v, p, now


def confirm(s, uid, fid):
    lock_user(s, uid)
    f, _, _, _, now = checked(s, uid, fid)
    if f["requires_reconfirmation"]:
        s.execute(update(F).where(F.c.id == fid).values(reconfirmed_at=now))
    s.commit()
    return {"confirmed": True}


def order_view(s, uid, oid):
    o = one(s, select(O).where(O.c.id == oid, O.c.user_id == uid))
    if not o:
        fail("Order not found", 404)
    o["items"] = rows(s, select(L).where(L.c.order_id == oid))
    o["events"] = rows(
        s, select(E).where(E.c.order_id == oid).order_by(E.c.sequence_no)
    )
    return o


def event(s, oid, previous, status, source):
    seq = (
        s.scalar(
            select(func.coalesce(func.max(E.c.sequence_no), 0)).where(
                E.c.order_id == oid
            )
        )
        + 1
    )
    s.execute(
        insert(E).values(
            order_id=oid,
            sequence_no=seq,
            previous_status=previous,
            status=status,
            source=source,
            message=status.replace("_", " ").title(),
        )
    )


def place(s, uid, fid):
    lock_user(s, uid)
    existing = one(s, select(O).where(O.c.user_id == uid, O.c.confirmation_id == fid))
    if existing:
        return order_view(s, uid, existing["id"])
    f, c, v, p, now = checked(s, uid, fid)
    if f["requires_reconfirmation"] and not f["reconfirmed_at"]:
        fail("Additional confirmation required")
    oid = uuid4()
    r = restaurant(s, c["restaurant_id"])
    s.execute(
        insert(O).values(
            id=oid,
            user_id=uid,
            restaurant_id=r["id"],
            restaurant_name=r["name"],
            cart_id=c["id"],
            confirmation_id=fid,
            subtotal=v["subtotal"],
            delivery_fee=v["delivery_fee"],
            total_amount=v["total_amount"],
            delivery_address_snapshot=jsonable_encoder(v["address"]),
            preference_snapshot=jsonable_encoder(p),
            eta_minutes=v["eta_minutes"],
            placed_at=now,
            estimated_delivery_at=now + timedelta(minutes=v["eta_minutes"]),
            next_transition_at=now + timedelta(seconds=15),
        )
    )
    for i in v["items"]:
        s.execute(
            insert(L).values(
                id=uuid4(),
                order_id=oid,
                **{k: x for k, x in i.items() if k not in ("id", "eligible")},
            )
        )
    s.execute(update(F).where(F.c.id == fid).values(status="consumed", consumed_at=now))
    s.execute(update(C).where(C.c.id == c["id"]).values(status="converted"))
    event(s, oid, None, "PLACED", "user")
    s.commit()
    return order_view(s, uid, oid)


def cancel(s, uid, oid, reason):
    lock_user(s, uid)
    o = one(s, select(O).where(O.c.id == oid, O.c.user_id == uid).with_for_update())
    if not o:
        fail("Order not found", 404)
    if o["status"] == "CANCELLED":
        return order_view(s, uid, oid)
    if o["status"] not in ("PLACED", "ACCEPTED"):
        fail("Order can no longer be cancelled")
    s.execute(
        update(O)
        .where(O.c.id == oid)
        .values(
            status="CANCELLED",
            cancelled_at=datetime.now(UTC),
            cancellation_reason=reason,
            next_transition_at=None,
        )
    )
    event(s, oid, o["status"], "CANCELLED", "user")
    s.commit()
    return order_view(s, uid, oid)
