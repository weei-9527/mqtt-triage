import io
import json
import unittest
from unittest.mock import patch
import mqtt_triage as m


class TriageTests(unittest.TestCase):
    def test_running_broker_network_path(self):
        e = m.evidence({"broker_process": "running", "tcp_from_client": "unreachable"})
        self.assertEqual(m.verdict(m.offline(e), e)["cause"], "network_path")

    def test_unknown_broker_can_still_auth_reject(self):
        e = m.evidence({"tcp_from_client": "reachable", "mqtt_connect": "auth_rejected"})
        self.assertEqual(m.verdict(m.offline(e), e)["cause"], "authentication")

    def test_tcp_failure_without_broker_state_is_ambiguous(self):
        e = m.evidence({"tcp_from_client": "unreachable"})
        self.assertEqual(m.verdict(m.offline(e), e)["cause"], "insufficient")

    def test_conflicting_observations_are_ambiguous(self):
        e = m.evidence({"broker_process": "stopped", "tcp_from_client": "reachable"})
        self.assertEqual(m.verdict(m.offline(e), e)["cause"], "insufficient")
        with self.assertRaises(m.Invalid):
            m.verdict({"cause": "broker_stopped", "evidence": ["broker_process"]}, e)

    def test_raw_log_is_not_allowed(self):
        with self.assertRaises(m.Invalid):
            m.evidence({"raw_log": "fake secret"})

    def test_free_text_is_not_allowed(self):
        with self.assertRaises(m.Invalid):
            m.evidence({"broker_process": "restart this service"})

    def test_fabricated_reference_is_rejected(self):
        with self.assertRaises(m.Invalid):
            m.verdict({"cause": "insufficient", "evidence": ["not_a_signal"]},
                      m.evidence({"broker_process": "running"}))

    def test_required_refs_must_be_cited(self):
        e = m.evidence({"tcp_from_client": "reachable", "mqtt_connect": "accepted"})
        with self.assertRaises(m.Invalid):
            m.verdict({"cause": "healthy", "evidence": ["mqtt_connect"]}, e)

    def test_network_issue_cannot_be_inferred_from_timeout(self):
        e = m.evidence({"broker_process": "running", "mqtt_connect": "no_response"})
        with self.assertRaises(m.Invalid):
            m.verdict({"cause": "network_path", "evidence": ["broker_process", "mqtt_connect"]}, e)

    def test_remote_plaintext_is_rejected(self):
        with self.assertRaises(m.Invalid):
            m.provider({}, base="http://example.net/v1", model="dummy")

    def test_provider_sends_enum_observations_and_reads_json(self):
        response = {"cause": "broker_stopped", "evidence": ["broker_process"]}
        encoded = json.dumps({"choices": [{"message": {"content": json.dumps(response)}}]}).encode()
        with patch.object(m, "build_opener") as build:
            build.return_value.open.return_value = io.BytesIO(encoded)
            e = m.evidence({"broker_process": "stopped"})
            self.assertEqual(m.provider(e, base="http://localhost:8080/v1", model="dummy"), response)
            req = build.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, "http://localhost:8080/v1/chat/completions")
            self.assertEqual(json.loads(json.loads(req.data)["messages"][1]["content"]), e)

    def test_redirect_handler_refuses_redirects(self):
        self.assertIsNone(m.NoRedirect().redirect_request(None, None, 307, None, {}, "https://example.org"))
