# Manufacturing Telemetry and Downtime Alerts



![Python](https://img.shields.io/badge/python-3.10+-blue)
![InfluxDB](https://img.shields.io/badge/InfluxDB-2.x-purple)
![License](https://img.shields.io/badge/license-MIT-green)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Farhad%20Ali%20Zahid-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/farhad-ali-zahid-99a846446)

A small DevOps / AIOps lab that watches a (simulated) factory floor.
Three fake machines send readings to *InfluxDB 2.x*. A monitor checks the
data every 10 seconds and fires a *webhook alert* when a machine goes down,
stops reporting, or comes back.

> Built as part of my learning-in-public journey toward AIOps and DevSecOps.

## How it works

mermaid
flowchart LR
    A["equipment.py<br/>3 simulated machines"] -->|"write every 5s"| B[("InfluxDB 2.x<br/>bucket: manufacturing")]
    B -->|"query every 10s"| C["downtime_monitor.py"]
    C -->|"DOWN / NO DATA / RECOVERED"| D["alert_webhook.py"]
    D -->|"HTTP POST (JSON)"| E["Webhook endpoint<br/>webhook.site / Slack / Discord"]


| Piece | Job |
|---|---|
| equipment.py | Simulates press-01, lathe-02, welder-03. Each reading has a 10% chance of being "down". |
| InfluxDB 2.x | Stores the time-series data in the manufacturing bucket. |
| downtime_monitor.py | Asks InfluxDB for the newest status per machine and decides if there is a problem. |
| alert_webhook.py | Sends the alert message as JSON to any webhook URL. |

### What is telemetry?

Telemetry is data that equipment sends out about itself: status, temperature,
runtime and timestamps. Here, equipment.py generates it, InfluxDB stores it,
and the monitor reads it to detect downtime.

### Data model

- *Measurement:* equipment
- *Tag:* machine (a label to search and group by)
- *Fields:* status (1 = up, 0 = down), temperature, runtime_seconds

### Alert rules

- status = 0 sends DOWNTIME: <machine> is DOWN
- No data for 30 seconds sends DOWNTIME: NO DATA from <machine>
- The machine reports 1 again, so RECOVERED: <machine> is back UP is sent
- One alert per outage, so there is no spam every 10 seconds

### Example output

text
Downtime monitor started. Press Ctrl+C to stop.
[ALERT SENT] DOWNTIME: lathe-02 is DOWN
[ALERT SENT] RECOVERED: lathe-02 is back UP
[ALERT SENT] DOWNTIME: welder-03 is DOWN
[ALERT SENT] RECOVERED: welder-03 is back UP


## Demo

### Telemetry being generated:
<img width="719" height="409" alt="telemetry png" src="https://github.com/user-attachments/assets/a1fd885e-09be-4c2a-a4f1-8deff003f88f" />


### Data stored in InfluxDB

<img width="933" height="430" alt="database-1" src="https://github.com/user-attachments/assets/3612b294-481b-4989-b5e3-a41b2cb4f201" />
 Drag the InfluxDB Data Explorer screenshot here -->

### Downtime detected by the monitor

<img width="617" height="244" alt="moniter png" src="https://github.com/user-attachments/assets/74d8b8c6-7d13-4fd7-9c94-1e1ed5e05150" />
<!-- Drag the monitor output screenshot here -->

### Alert received on the webhook
<img width="863" height="146" alt="alert png" src="https://github.com/user-attachments/assets/1d3b9bb0-ac67-496d-99e5-674354bc2ba1" />


## Project structure

text
influx-downtime-monitor/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── influx_env.example.sh      # copy to influx_env.sh and fill in
├── equipment.py
├── downtime_monitor.py
└── alert_webhook.py


## Quick start (Ubuntu 22.04)

### 1. Install InfluxDB 2.x

bash
sudo mkdir -p /etc/apt/keyrings
sudo curl -fsSL https://repos.influxdata.com/influxdata-archive.key -o /etc/apt/keyrings/influxdata-archive.asc
echo 'deb [signed-by=/etc/apt/keyrings/influxdata-archive.asc] https://repos.influxdata.com/debian stable main' | sudo tee /etc/apt/sources.list.d/influxdata.list
sudo apt-get update
sudo apt-get install -y influxdb2 influxdb2-cli
sudo systemctl enable --now influxdb


### 2. First-time setup and token

bash
influx setup --username admin --password 'CHOOSE_A_STRONG_PASSWORD' --org myorg --bucket manufacturing --force
influx auth create --all-access --org myorg --description lab-token --json


Copy the token value from the output. *It is shown only once.*

### 3. Get the code and install packages

bash
git clone https://github.com/farhadalizahid/influx-downtime-monitor.git
cd influx-downtime-monitor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt


### 4. Configure

Get a free test URL from [webhook.site](https://webhook.site), then:

bash
cp influx_env.example.sh influx_env.sh
nano influx_env.sh        # paste your token and webhook URL
source influx_env.sh


### 5. Run (two terminals)

bash
# Terminal 1
python3 equipment.py


bash
# Terminal 2 (activate the venv and run: source influx_env.sh)
python3 downtime_monitor.py


Within a minute or two a machine will randomly go down, and the alert appears on
your webhook page.

### Test the webhook on its own

bash
python3 -c "import alert_webhook; alert_webhook.send_alert('test alert')"


### See the data in the InfluxDB UI

Open http://YOUR_SERVER_IP:8086, log in, open *Data Explorer*, switch to the
Script Editor and run:

text
from(bucket: "manufacturing")
  |> range(start: -15m)
  |> filter(fn: (r) => r._measurement == "equipment" and r._field == "temperature")


## Configuration

| Variable | Meaning | Default |
|---|---|---|
| INFLUX_URL | InfluxDB address | http://localhost:8086 |
| INFLUX_TOKEN | API token | (none) |
| INFLUX_ORG | Organization name | myorg |
| INFLUX_BUCKET | Bucket (database) name | manufacturing |
| WEBHOOK_URL | Where alerts are sent | (none, alerts only print) |

Tuning knobs live at the top of each script: DOWN_CHANCE, INTERVAL_SECONDS,
CHECK_EVERY_SECONDS, NO_DATA_WINDOW.

## Troubleshooting (problems I actually hit)

| Symptom | Cause and fix |
|---|---|
| NO_PUBKEY and Unable to locate package influxdb2 | The old compat key is outdated. Use the current influxdata-archive.key as shown above. |
| trying to overwrite '/usr/bin/influx' | The old 1.x CLI package is still installed. Run sudo apt-get remove --purge -y influxdb-client influxdb. |
| Unit file influxdb.service is masked | Run sudo systemctl unmask influxdb. |
| Browser shows 404 page not found on port 8086 | You are running InfluxDB 1.x, which has no web UI. Install 2.x. |
| Token column empty in influx auth list | Existing tokens are hidden. Create a new one with influx auth create. |
| 404 Not Found from the webhook | The URL still has placeholder text. Use your real URL and *restart the monitor*, because it reads the URL at startup. |
| 429 from webhook.site | Free URLs are rate limited. Create a new webhook URL or use Slack/Discord. |
| UI not reachable from my laptop | Open port 8086 in the cloud security list and in the server firewall. |

## Security notes

- Never commit your token. influx_env.sh is in .gitignore.
- Treat your webhook URL as private. Anyone with it can post to it.
- Restrict firewall rules to your own IP (/32) and close them after the lab.
- This is a lab setup, not production hardening.

## Known limitations and next ideas

- The monitor looks only at the newest reading, so an outage shorter than the check interval can be missed.
- The alerted memory is lost when the monitor restarts.
- If sending an alert fails, the monitor does not retry.
- Ideas: Telegraf for real host metrics, a Grafana dashboard, Slack or Discord alerts, systemd services, Docker Compose, and unit tests.

## What I learned

- Time-series data: measurements, tags, fields and buckets
- Writing and querying InfluxDB 2.x from Python (Flux queries)
- Webhooks as simple HTTP endpoints
- Debugging real package, key and service problems on Linux

## Author

*Farhad Ali Zahid*, AI Operations student at Al Nafi (Linux, AWS, Cloud, DevOps)
[LinkedIn](https://www.linkedin.com/in/farhad-ali-zahid-99a846446)

## License

MIT. See [LICENSE](LICENSE).
