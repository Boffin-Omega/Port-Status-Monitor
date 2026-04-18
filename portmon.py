"""
POX component for monitoring OpenFlow switch port status changes.
"""

import json
from datetime import datetime
import time

from pox.core import core


log = core.getLogger()


class PortStatusMonitor(object):
    """
    Wires POX OpenFlow events for switch and port lifecycle visibility.
    """

    def __init__(
        self,
        log_path="port-status-events.jsonl",
        flap_window_sec=60,
        flap_threshold=3,
    ):
        self.switches = {}
        self.log_path = log_path
        self.flap_window_sec = int(flap_window_sec)
        self.flap_threshold = int(flap_threshold)
        core.openflow.addListeners(self)
        log.info(
            "PortStatusMonitor started (log_path=%s flap_window_sec=%s flap_threshold=%s)",
            log_path,
            self.flap_window_sec,
            self.flap_threshold,
        )

    def _handle_ConnectionUp(self, event):
        dpid = event.dpid
        self.switches.setdefault(dpid, {})
        log.info("Switch connected: %s", dpid)

    def _handle_ConnectionDown(self, event):
        dpid = event.dpid
        self.switches.pop(dpid, None)
        log.info("Switch disconnected: %s", dpid)

    def _handle_PortStatus(self, event):
        dpid = event.dpid
        desc = event.ofp.desc
        port = desc.port_no
        new_is_up = self._is_port_up(desc)

        ports = self.switches.setdefault(dpid, {})
        old_record = ports.get(port)
        old_is_up = old_record["is_up"] if old_record else None

        ports[port] = {
            "name": desc.name,
            "hw_addr": str(desc.hw_addr),
            "is_up": new_is_up,
            "history": old_record["history"] if old_record else [],
        }

        if old_is_up != new_is_up:
            old_status = self._to_status(old_is_up)
            new_status = self._to_status(new_is_up)
            self._write_change_event(
                dpid=dpid,
                port=port,
                port_name=desc.name,
                old_status=old_status,
                new_status=new_status,
            )
            log.info(
                "Port state changed dpid=%s port=%s old=%s new=%s",
                dpid,
                port,
                old_status,
                new_status,
            )
            self._emit_alerts(dpid=dpid, port=port, old_status=old_status, new_status=new_status)
        else:
            log.debug("No status change dpid=%s port=%s", dpid, port)

    @staticmethod
    def _is_port_up(desc):
        link_down = bool(desc.state & 1)  # OFPPS_LINK_DOWN
        admin_down = bool(desc.config & 1)  # OFPPC_PORT_DOWN
        return not (link_down or admin_down)

    @staticmethod
    def _to_status(is_up):
        if is_up is None:
            return "UNKNOWN"
        return "UP" if is_up else "DOWN"

    def _write_change_event(self, dpid, port, port_name, old_status, new_status):
        event = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": "port_status_change",
            "dpid": str(dpid),
            "port_no": port,
            "port_name": port_name,
            "old_status": old_status,
            "new_status": new_status,
        }
        with open(self.log_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")

    def _emit_alerts(self, dpid, port, old_status, new_status):
        port_record = self.switches[dpid][port]
        now = time.time()

        history = port_record["history"]
        history.append(now)
        min_ts = now - self.flap_window_sec
        port_record["history"] = [ts for ts in history if ts >= min_ts]

        if new_status == "DOWN":
            log.warn("ALERT critical: port down dpid=%s port=%s", dpid, port)
        elif old_status == "DOWN" and new_status == "UP":
            log.info("ALERT info: port recovered dpid=%s port=%s", dpid, port)

        if len(port_record["history"]) >= self.flap_threshold:
            log.warn(
                "ALERT warning: port flapping dpid=%s port=%s transitions=%s window=%ss",
                dpid,
                port,
                len(port_record["history"]),
                self.flap_window_sec,
            )


def launch(log_path="port-status-events.jsonl", flap_window_sec=60, flap_threshold=3):
    """
    POX launch hook.
    """

    core.registerNew(
        PortStatusMonitor,
        log_path=log_path,
        flap_window_sec=flap_window_sec,
        flap_threshold=flap_threshold,
    )
