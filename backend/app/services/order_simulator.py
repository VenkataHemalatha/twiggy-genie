import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.core.database import SessionLocal
from app.services.commerce_service import O, event, rows

NEXT = {
    "PLACED": "ACCEPTED",
    "ACCEPTED": "PREPARING",
    "PREPARING": "OUT_FOR_DELIVERY",
    "OUT_FOR_DELIVERY": "DELIVERED",
}


def advance_due():
    with SessionLocal() as s:
        now = datetime.now(UTC)
        for o in rows(
            s,
            select(O)
            .where(O.c.status.in_(NEXT), O.c.next_transition_at <= now)
            .order_by(O.c.next_transition_at)
            .limit(100)
            .with_for_update(skip_locked=True),
        ):
            status = NEXT[o["status"]]
            values = {
                "status": status,
                "next_transition_at": now + timedelta(seconds=15)
                if status != "DELIVERED"
                else None,
            }
            if status == "DELIVERED":
                values["delivered_at"] = now
            s.execute(update(O).where(O.c.id == o["id"]).values(**values))
            event(s, o["id"], o["status"], status, "simulator")
        s.commit()


async def run_simulator(stop):
    while not stop.is_set():
        try:
            await asyncio.to_thread(advance_due)
        except Exception:
            logging.getLogger(__name__).exception("Order simulator iteration failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=2)
        except TimeoutError:
            pass
