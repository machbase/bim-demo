"""Replay all point values on the virtual timeline. One writer per local instance."""

import time, json, fcntl, argparse
import numpy as np
import paho.mqtt.client as mqtt
from neo import token, query, data
from prepare_b59 import ASOF

origin = int(ASOF.timestamp()) * 10**9
step = 60 * 10**9


def positions():
    return dict(
        query(
            "select name,max(time) from BEMS_DATA where time>=to_date('2026-12-16 11:59:00') group by name"
        )
    )


def send(count, interval):
    lock = (data / "mqtt.lock").open("w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    graph = json.loads((data / "graph.json").read_text())
    points = [p for p in graph["nodes"] if p.get("tag")]
    series = dict(np.load(data / "series.npz"))
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set(token)
    client.connect("127.0.0.1", 15653)
    client.loop_start()
    try:
        for i in range(count):
            start = time.monotonic()
            last = positions()
            assert set(last) == set(series)
            t = min(last.values()) + step
            j = ((t - origin) // step) % 43200
            rows = []
            for p in points:
                tag = p["tag"]
                if last[tag] < t:
                    rows.append(
                        [
                            tag,
                            t,
                            float(series[tag][j]),
                            p["cls"],
                            p["owner"] if p["metric"] != "TEMP" else "",
                            p["unit"],
                        ]
                    )
            body = {
                "data": {
                    "columns": [
                        "NAME",
                        "TIME",
                        "VALUE",
                        "POINT_CLASS",
                        "SPACE_CODE",
                        "UNIT",
                    ],
                    "rows": rows,
                }
            }
            m = client.publish("db/append/BEMS_DATA:json", json.dumps(body), qos=1)
            m.wait_for_publish(timeout=10)
            for _ in range(25):
                time.sleep(1)
                if min(positions().values()) >= t:
                    break
            else:
                raise RuntimeError("MQTT append incomplete")
            print(t, len(rows), flush=True)
            if i < count - 1:
                time.sleep(max(0, interval - time.monotonic() + start))
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--minutes", type=int, default=60)
    p.add_argument("--interval", type=float, default=60)
    args = p.parse_args()
    send(args.minutes, args.interval)
