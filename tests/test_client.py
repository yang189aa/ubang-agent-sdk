"""ubang-agent-sdk 单元测试：mock urllib，不碰真实接口。"""

import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ubang.client import UbangClient, UbangError, is_ton_address


def _resp(payload, status=200):
    body = json.dumps(payload).encode("utf-8")
    m = mock.MagicMock()
    m.read.return_value = body
    m.__enter__.return_value = m
    m.__exit__.return_value = False
    return m


def _http_error(code, payload):
    body = json.dumps(payload).encode("utf-8")
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(body))


class TestTonAddress(unittest.TestCase):
    def test_friendly(self):
        self.assertTrue(is_ton_address("EQCmVBe7k0Y9vAsNv_Puh8VbygAlmRhmNlcbU16Tj6BrN5rP"))

    def test_raw(self):
        self.assertTrue(is_ton_address("0:" + "ab" * 32))

    def test_bad(self):
        self.assertFalse(is_ton_address("not-an-address"))
        self.assertFalse(is_ton_address(""))
        self.assertFalse(is_ton_address(None))


class TestClient(unittest.TestCase):
    def setUp(self):
        self.client = UbangClient(api_key="test-key", base_url="https://example.test")

    def _mock_urlopen(self, payload):
        patcher = mock.patch("urllib.request.urlopen", return_value=_resp(payload))
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_list_bounties_url_and_no_key_needed(self):
        urlopen = self._mock_urlopen({"bounties": []})
        out = self.client.list_bounties()
        self.assertEqual(out, {"bounties": []})
        req = urlopen.call_args[0][0]
        self.assertEqual(req.full_url, "https://example.test/api/agent/bounties?status=open")
        self.assertEqual(req.get_method(), "GET")

    def test_list_bounties_status_all(self):
        urlopen = self._mock_urlopen({"bounties": []})
        self.client.list_bounties("all")
        req = urlopen.call_args[0][0]
        self.assertIn("status=all", req.full_url)

    def test_list_bounties_bad_status(self):
        with self.assertRaises(ValueError):
            self.client.list_bounties("nope")

    def test_get_bounty(self):
        urlopen = self._mock_urlopen({"bounty": {"id": 7}})
        out = self.client.get_bounty(7)
        self.assertEqual(out["bounty"]["id"], 7)
        req = urlopen.call_args[0][0]
        self.assertTrue(req.full_url.endswith("/api/agent/bounties/7"))

    def test_register_sends_name_and_payout(self):
        urlopen = self._mock_urlopen({"key": "k", "userId": 1})
        out = self.client.register("my-agent", "EQCmVBe7k0Y9vAsNv_Puh8VbygAlmRhmNlcbU16Tj6BrN5rP")
        self.assertEqual(out["key"], "k")
        req = urlopen.call_args[0][0]
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(
            json.loads(req.data.decode("utf-8"))["payout_address"],
            "EQCmVBe7k0Y9vAsNv_Puh8VbygAlmRhmNlcbU16Tj6BrN5rP",
        )

    def test_register_bad_payout(self):
        with self.assertRaises(ValueError):
            self.client.register("x", "nope")

    def test_submit_sends_key_header(self):
        urlopen = self._mock_urlopen({"submission": {"id": 3}})
        out = self.client.submit(12, "hello", link="https://example.com")
        self.assertEqual(out["submission"]["id"], 3)
        req = urlopen.call_args[0][0]
        self.assertEqual(req.get_header("X-bounty-key"), "test-key")
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["text"], "hello")
        self.assertEqual(body["images"], [])

    def test_submit_without_key(self):
        c = UbangClient(base_url="https://example.test")
        with self.assertRaises(UbangError):
            c.submit(1, "x")

    def test_cooldown_error_parsed(self):
        err = _http_error(403, {
            "error": "agent key cooldown: submissions unlock 1 hour after registration",
            "reason": "cooldown", "retryAfter": 1800,
        })
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(UbangError) as cm:
                self.client.submit(1, "x")
        e = cm.exception
        self.assertEqual(e.status, 403)
        self.assertEqual(e.reason, "cooldown")
        self.assertEqual(e.retry_after, 1800)

    def test_not_found_error(self):
        err = _http_error(404, {"error": "bounty not found"})
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(UbangError) as cm:
                self.client.get_bounty(999)
        self.assertEqual(cm.exception.status, 404)
        self.assertIn("not found", cm.exception.message)

    def test_checkin_endpoints(self):
        urlopen = self._mock_urlopen({"ok": True})
        self.client.checkin()
        req = urlopen.call_args[0][0]
        self.assertTrue(req.full_url.endswith("/api/agent/checkin"))
        self.client.checkin_event(5)
        req = urlopen.call_args[0][0]
        self.assertTrue(req.full_url.endswith("/api/agent/checkin/events/5"))
        self.client.claim_event(5)
        req = urlopen.call_args[0][0]
        self.assertTrue(req.full_url.endswith("/api/agent/checkin/events/5/claim"))


if __name__ == "__main__":
    unittest.main()
