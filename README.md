# POX Port Status Monitor

`portmon.py` is a POX component that monitors OpenFlow switch port state changes.

## Features

- Detects port up/down transitions from `PortStatus` events
- Tracks per-switch and per-port state in memory
- Logs status transitions as JSON lines to disk
- Generates alerts for down, recovery, and flap events
- Prints periodic current status snapshots to POX logs

## Install

Copy `portmon.py` into your POX `ext/` directory:

```bash
cp portmon.py /path/to/pox/ext/portmon.py
```

## Run

Example POX launch:

```bash
./pox.py log.level --INFO openflow.of_01 ext.portmon
```

With custom options:

```bash
./pox.py log.level --INFO openflow.of_01 ext.portmon \
  --log_path=/tmp/port-events.jsonl \
  --flap_window_sec=60 \
  --flap_threshold=3 \
  --display_interval_sec=15
```

## Event Log Format

Each transition is appended as one JSON line:

```json
{"timestamp":"2026-04-18T10:20:30.123456Z","event_type":"port_status_change","dpid":"00-00-00-00-00-01","port_no":2,"port_name":"s1-eth2","old_status":"UP","new_status":"DOWN"}
```

## Validate with Mininet

1. Start POX with `ext.portmon`
2. Start Mininet with remote controller:
   ```bash
   sudo mn --topo single,2 --controller remote
   ```
3. Toggle links and watch alerts/logs:
   ```bash
   mininet> link s1 h1 down
   mininet> link s1 h1 up
   ```

You should see transition logs, alert lines, and periodic status snapshots in POX output.
