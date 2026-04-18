"""
POX component for monitoring OpenFlow switch port status changes.
"""

from pox.core import core


log = core.getLogger()


class PortStatusMonitor(object):
    """
    Wires POX OpenFlow events for switch and port lifecycle visibility.
    """

    def __init__(self):
        self.switches = {}
        core.openflow.addListeners(self)
        log.info("PortStatusMonitor started")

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


def launch():
    """
    POX launch hook.
    """

    core.registerNew(PortStatusMonitor)
