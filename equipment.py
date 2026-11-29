import os
import random
import time

from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

URL = os.environ.get("INFLUX_URL", "http://localhost:8086")
TOKEN = os.environ.get("INFLUX_TOKEN", "")
ORG = os.environ.get("INFLUX_ORG", "myorg")
BUCKET = os.environ.get("INFLUX_BUCKET", "manufacturing")

MACHINES = ["press-01", "lathe-02", "welder-03"]
INTERVAL_SECONDS = 5
DOWN_CHANCE = 0.10

runtime = {name: 0 for name in MACHINES}


def make_reading(name):
    is_down = random.random() < DOWN_CHANCE
    if is_down:
        status = 0
        temperature = round(random.uniform(20, 30), 1)
    else:
        status = 1
        temperature = round(random.uniform(55, 95), 1)
        runtime[name] += INTERVAL_SECONDS
    return status, temperature, runtime[name]


def main():
    client = InfluxDBClient(url=URL, token=TOKEN, org=ORG)
    write_api = client.write_api(write_options=SYNCHRONOUS)
    print("Equipment simulator started. Press Ctrl+C to stop.")
    while True:
        for name in MACHINES:
            status, temperature, run_seconds = make_reading(name)
            point = (
                Point("equipment")
                .tag("machine", name)
                .field("status", status)
                .field("temperature", temperature)
                .field("runtime_seconds", run_seconds)
            )
            write_api.write(bucket=BUCKET, record=point)
            state = "UP" if status == 1 else "DOWN"
            print(name, state, temperature, "C", run_seconds, "s")
        time.sleep(INTERVAL_SECONDS)


main()
