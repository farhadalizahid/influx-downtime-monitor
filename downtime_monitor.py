import os
import time

from influxdb_client import InfluxDBClient

from alert_webhook import send_alert

URL = os.environ.get("INFLUX_URL", "http://localhost:8086")
TOKEN = os.environ.get("INFLUX_TOKEN", "")
ORG = os.environ.get("INFLUX_ORG", "myorg")
BUCKET = os.environ.get("INFLUX_BUCKET", "manufacturing")

MACHINES = ["press-01", "lathe-02", "welder-03"]
CHECK_EVERY_SECONDS = 10
NO_DATA_WINDOW = "30s"

alerted = set()


def latest_status(query_api):
    query = (
        'from(bucket: "' + BUCKET + '") '
        "|> range(start: -" + NO_DATA_WINDOW + ") "
        '|> filter(fn: (r) => r._measurement == "equipment" and r._field == "status") '
        "|> last()"
    )
    result = {}
    for table in query_api.query(query, org=ORG):
        for record in table.records:
            result[record.values.get("machine")] = int(record.get_value())
    return result


def check(query_api):
    statuses = latest_status(query_api)
    for name in MACHINES:
        status = statuses.get(name)
        if status is None:
            problem = "NO DATA from " + name + " for " + NO_DATA_WINDOW
        elif status == 0:
            problem = name + " is DOWN"
        else:
            problem = None

        if problem and name not in alerted:
            send_alert("DOWNTIME: " + problem)
            alerted.add(name)
        elif problem is None and name in alerted:
            send_alert("RECOVERED: " + name + " is back UP")
            alerted.discard(name)


def main():
    client = InfluxDBClient(url=URL, token=TOKEN, org=ORG)
    query_api = client.query_api()
    print("Downtime monitor started. Press Ctrl+C to stop.")
    while True:
        try:
            check(query_api)
        except Exception as error:
            print("[MONITOR ERROR]", error)
        time.sleep(CHECK_EVERY_SECONDS)


main()
