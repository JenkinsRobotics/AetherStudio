import socket
import unittest
from unittest.mock import patch
import promote

class ResolutionTests(unittest.TestCase):
    def test_batch_caches_resolution_and_restores_system_resolver(self):
        records=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('10.25.0.243',8780))]
        with patch.object(socket,'getaddrinfo',return_value=records) as resolver:
            with promote.resolved_origin('https://aetherstudio.local:8780/'):
                for _ in range(10):self.assertEqual(socket.getaddrinfo('aetherstudio.local',8780,0,socket.SOCK_STREAM),records)
                self.assertEqual(resolver.call_count,1)
                socket.getaddrinfo('another.local',8780)
                self.assertEqual(resolver.call_count,2)
            self.assertIs(socket.getaddrinfo,resolver)
    def test_transient_dns_and_exception_keep_resolution_scoped(self):
        records=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('10.25.0.243',8780))]
        with patch.object(socket,'getaddrinfo',side_effect=[socket.gaierror(),records]) as resolver, patch.object(promote.time,'sleep'):
            with self.assertRaises(ValueError):
                with promote.resolved_origin('https://aetherstudio.local:8780'):
                    self.assertEqual(socket.getaddrinfo('aetherstudio.local',8780),records)
                    raise ValueError('test cleanup')
            self.assertIs(socket.getaddrinfo,resolver)
            self.assertEqual(resolver.call_count,2)

if __name__=='__main__':unittest.main()
