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
        core.openflow.addListeners(self)
        log.info("PortStatusMonitor started")

    def _handle_ConnectionUp(self, event):
        dpid = event.dpid
        log.info("Switch connected: %s", dpid)

    def _handle_ConnectionDown(self, event):
        dpid = event.dpid
        log.info("Switch disconnected: %s", dpid)

    def _handle_PortStatus(self, event):
        dpid = event.dpid
        port = event.ofp.desc.port_no
        log.debug("PortStatus event received dpid=%s port=%s", dpid, port)


def launch():
    """
    POX launch hook.
    """

    core.registerNew(PortStatusMonitor)
