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
./pox.py log.level --INFO openflow.of_01 --port=6653 portmon
```

With custom options:

```bash
./pox.py log.level --INFO openflow.of_01 --port=6653 portmon \
  --log_path=/tmp/port-events.jsonl \
  --flap_window_sec=60 \
  --flap_threshold=3 \
  --display_interval_sec=3
```

## Event Log Format

Each transition is appended as one JSON line:

```json
{"timestamp":"2026-04-18T10:20:30.123456Z","event_type":"port_status_change","dpid":"00-00-00-00-00-01","port_no":2,"port_name":"s1-eth2","old_status":"UP","new_status":"DOWN"}
```

## Verification

1. Start POX with the monitor enabled:
   ```bash
   cd ~/pox
   ./pox.py log.level --INFO openflow.of_01 --port=6653 portmon \
     --log_path=/tmp/port-events.jsonl \
     --flap_window_sec=60 \
     --flap_threshold=3 \
     --display_interval_sec=3
   ```
2. In a second terminal, reset and start Mininet connected to POX:
   ```bash
   sudo mn -c
   sudo mn --topo single,2 --controller remote,ip=127.0.0.1,port=6653 --switch ovsk,protocols=OpenFlow10
   ```
3. In the Mininet CLI, toggle one link several times:
   ```bash
   mininet> link s1 h1 down
   mininet> link s1 h1 up
   mininet> link s1 h1 down
   mininet> link s1 h1 up
   mininet> exit
   ```
4. In a third terminal, verify structured logs:
   ```bash
   tail -n 20 /tmp/port-events.jsonl
   ```
5. Confirm controller output includes:
   - switch connection/disconnection messages
   - `Port state changed ... old=... new=...`
   - `ALERT critical` for down events
   - `ALERT info` for recovery events
   - `ALERT warning` for flap detection
   - recurring `Current port status snapshot` lines

If these checks pass, setup and monitoring are working correctly.
