"""
POX component for monitoring OpenFlow switch port status changes.
"""

import json
from datetime import datetime

from pox.core import core


log = core.getLogger()


class PortStatusMonitor(object):
    """
    Wires POX OpenFlow events for switch and port lifecycle visibility.
    """

    def __init__(self, log_path="port-status-events.jsonl"):
        self.switches = {}
        self.log_path = log_path
        core.openflow.addListeners(self)
        log.info("PortStatusMonitor started (log_path=%s)", log_path)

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


def launch(log_path="port-status-events.jsonl"):
    """
    POX launch hook.
    """

    core.registerNew(PortStatusMonitor, log_path=log_path)
