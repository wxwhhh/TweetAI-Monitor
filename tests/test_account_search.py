import os
import tempfile
import unittest
from datetime import datetime
from unittest.mock import Mock, patch

from twitter_ai_monitor import TwitterAIMonitor


@patch.dict(os.environ, {}, clear=True)
@patch("twitter_ai_monitor.requests.get")
class AccountSearchTest(unittest.TestCase):
    def read(self):
        with tempfile.TemporaryDirectory() as folder, patch("twitter_ai_monitor.OpenAI"):
            monitor = TwitterAIMonitor("old", "", "", data_dir=folder)
            return monitor.get_tweets_from_account("ada", datetime(2024, 1, 1), datetime(2024, 1, 2))

    def test_repeated_cursor(self, get):
        os.environ["BLIPBIRD_API_KEY"] = "new"
        get.side_effect = [
            Mock(status_code=200, json=Mock(return_value={
                "data": {"tweets": [{"id": i}]}, "has_next_page": True, "next_cursor": "same"
            })) for i in ("1", "2")
        ]
        self.assertEqual([t["author"] for t in self.read()], ["ada", "ada"])
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/tweet/advanced_search")
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "new")
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    def test_legacy_discontinued(self, get):
        get.return_value = Mock(status_code=410)
        with self.assertRaisesRegex(RuntimeError, "410"):
            self.read()
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "old")
        self.assertTrue(get.call_args.args[0].startswith("https://api.twitterapi.io/"))

    def test_provider_error(self, get):
        os.environ["BLIPBIRD_API_KEY"] = "new"
        get.return_value = Mock(status_code=200, json=Mock(return_value={"status": "error"}))
        with self.assertRaises(RuntimeError):
            self.read()
