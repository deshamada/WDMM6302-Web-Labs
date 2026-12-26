"""Each process owns a different group, so both groups receive the entire stream."""
import os
import sys
import time
import redis


def process(role, value):
    if role == "seats":
        return f"{30 - value} free desks"
    return "Busy" if value >= 24 else "Normal"


def consume(prefix, role, hold):
    db = redis.Redis.from_url(os.environ["LAB_REDIS"], decode_responses=True, protocol=2)
    source, output = prefix + "readings", prefix + "out"
    name = role + "-1"
    db.set(prefix + role + "-ready", 1, ex=120)
    # Start with this same consumer's unacknowledged entries, then read new ones.
    cursor = "0-0"
    while True:
        items = db.xreadgroup(role, name, {source: cursor}, count=1,
                              block=1000 if cursor == ">" else None)
        if not items or not items[0][1]:
            cursor = ">"
            continue
        event_id, data = items[0][1][0]
        if hold and int(data["seq"]) == 41:
            db.set(prefix + "held", event_id, ex=120)
            # The producer terminates this process here, before results or XACK.
            while True:
                time.sleep(1)
        result = dict(data, role=role, text=process(role, int(data["used"])),
                      recovery=int(cursor != ">"), stream_id=event_id)
        # Publish the result and acknowledge the input in one Redis transaction.
        with db.pipeline(transaction=True) as batch:
            batch.xadd(output, result)
            batch.xack(source, role, event_id)
            batch.execute()


if __name__ == "__main__":
    consume(sys.argv[1], sys.argv[2], "--hold" in sys.argv)
