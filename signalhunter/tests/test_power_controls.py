import unittest
from unittest.mock import patch
import server

class PowerControls(unittest.TestCase):
    def test_reject_shutdown_and_unconfirmed(self):
        with self.assertRaises(ValueError):server.request_power({'action':'shutdown','confirmed':True})
        with self.assertRaises(ValueError):server.request_power({'action':'reboot'})
    def test_requires_setup(self):
        with patch.object(server,'power_available',return_value=False):
            with self.assertRaises(ValueError):server.request_power({'action':'reboot','confirmed':True})
    def test_reconnect_request(self):
        old=dict(server.state); recovery=dict(server.RECOVERY)
        server.POWER.clear()
        try:
            server.state.update(mode='idle')
            with patch.object(server,'operation_pending',return_value=False),patch('server.threading.Thread') as worker:
                self.assertTrue(server.request_power({'action':'reconnect','confirmed':True})['accepted'])
                self.assertTrue(server.POWER.is_set())
                worker.return_value.start.assert_called_once()
        finally:
            server.POWER.clear();server.state.clear();server.state.update(old);server.RECOVERY.clear();server.RECOVERY.update(recovery)
    def test_cancel_if_not_idle(self):
        recovery=dict(server.RECOVERY);server.POWER.set()
        try:
            with patch.object(server,'wait_idle',return_value=False),patch('server.subprocess.run') as run:
                server.power_worker('reconnect',False,None)
                run.assert_not_called()
                self.assertFalse(server.POWER.is_set())
                self.assertIn('cancelled',server.RECOVERY['message'])
        finally:server.POWER.clear();server.RECOVERY.clear();server.RECOVERY.update(recovery)
