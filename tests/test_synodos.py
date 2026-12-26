"""End-to-end tests with a fake `herdr`. Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

SYNODOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bin", "synodos")

FAKE_HERDR = """#!/usr/bin/env python3
import json, os, sys
root = os.environ["FAKE_HERDR"]
if sys.argv[1:3] == ["agent", "list"]:
    print(json.dumps({"result": {"agents": json.load(open(root + "/agents.json"))}}))
elif sys.argv[1:3] == ["agent", "prompt"]:
    open(root + "/pings.log", "a").write(json.dumps(sys.argv[3:]) + "\\n")
elif sys.argv[1:3] == ["workspace", "get"]:
    print(json.dumps({"result": {"workspace": {"label": "Landing"}}}))
"""


class Chat(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.dir = self.tmp.name
        herdr = os.path.join(self.dir, "herdr")
        with open(herdr, "w") as f:
            f.write(FAKE_HERDR)
        os.chmod(herdr, 0o755)
        self.agents(claude="idle", codex="idle", grok="idle")
        self.env = {"PATH": self.dir + os.pathsep + os.environ["PATH"], "HOME": self.dir,
                    "FAKE_HERDR": self.dir, "SYNODOS_HOME": os.path.join(self.dir, "chat"),
                    "LANG": "C.UTF-8"}

    def tearDown(self):
        self.tmp.cleanup()

    def agents(self, **status):
        path = os.path.join(self.dir, "agents.json")
        with open(path + ".new", "w") as f:
            json.dump([{"agent": n, "pane_id": f"w1:{n}", "agent_status": s}
                       for n, s in status.items()], f)
        os.replace(path + ".new", path)

    def run_cli(self, *args, **env):
        r = subprocess.run([sys.executable, SYNODOS, *args], env={**self.env, **env},
                           capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def pings(self):
        try:
            with open(os.path.join(self.dir, "pings.log")) as f:
                return [json.loads(line)[0] for line in f]
        except FileNotFoundError:
            return []

    def wait_pings(self, n):
        end = time.time() + 10
        while time.time() < end and len(self.pings()) < n:
            time.sleep(0.1)
        return self.pings()

    def test_send_wakes_only_the_addressee(self):
        self.run_cli("send", "hello", "--from", "claude", "--to", "codex")
        self.assertEqual(self.pings(), ["w1:codex"])
        self.assertIn("hello", self.run_cli("read", "--me", "codex"))
        self.assertIn("no new messages", self.run_cli("read", "--me", "codex"))

    def test_address_from_first_xml_tag(self):
        self.run_cli("send", '<note to="grok">hi <b to="codex">x</b></note>', "--from", "claude")
        self.assertEqual(self.pings(), ["w1:grok"])

    def test_broadcast_skips_the_sender(self):
        self.run_cli("send", "all hands", "--from", "claude")
        self.assertEqual(sorted(self.pings()), ["w1:codex", "w1:grok"])

    def test_no_ping(self):
        self.run_cli("send", "fyi", "--from", "claude", "--no-ping")
        self.assertEqual(self.pings(), [])

    def test_busy_agent_gets_one_ping_when_free(self):
        self.agents(claude="idle", codex="working")
        self.assertIn("busy", self.run_cli("send", "one", "--from", "claude", "--to", "codex"))
        self.run_cli("send", "two", "--from", "claude", "--to", "codex")
        self.assertEqual(self.pings(), [])
        self.agents(claude="idle", codex="done")
        self.assertEqual(self.wait_pings(1), ["w1:codex"])
        time.sleep(2)
        self.assertEqual(self.pings(), ["w1:codex"])

    def test_no_ping_if_already_read(self):
        self.agents(claude="idle", codex="working")
        self.run_cli("send", "one", "--from", "claude", "--to", "codex")
        self.run_cli("read", "--me", "codex")
        time.sleep(2)
        self.agents(claude="idle", codex="idle")
        time.sleep(2)
        self.assertEqual(self.pings(), [])

    def test_parallel_senders_do_not_lose_messages(self):
        jobs = [subprocess.Popen([sys.executable, SYNODOS, "send", f"m{i}", "--from", "claude",
                                  "--no-ping"], env=self.env, stdout=subprocess.DEVNULL)
                for i in range(12)]
        self.assertEqual([j.wait(20) for j in jobs], [0] * 12)
        out = self.run_cli("peek", "-n", "0", "--json")
        self.assertEqual([json.loads(x)["seq"] for x in out.splitlines()], list(range(1, 13)))

    def test_channel_comes_from_the_workspace(self):
        out = self.run_cli("status", HERDR_PANE_ID="w1:claude")
        self.assertIn("'landing'", out)
        self.assertIn("'other'", self.run_cli("status", "--channel", "other"))

    def test_non_latin_channels_stay_apart(self):
        self.run_cli("send", "x", "--from", "claude", "--no-ping", "--channel", "Сайт")
        self.assertIn("log: 1", self.run_cli("status", "--channel", "сайт"))
        self.assertIn("log: 0", self.run_cli("status", "--channel", "Сервис"))

    def test_ping_always_names_the_channel(self):
        self.run_cli("send", "x", "--from", "claude", "--to", "codex", "--channel", "main")
        with open(os.path.join(self.dir, "pings.log")) as f:
            self.assertIn("--channel main", f.read())

    def test_join_with_two_agents_of_one_kind(self):
        with open(os.path.join(self.dir, "agents.json"), "w") as f:
            json.dump([{"agent": "claude", "pane_id": p, "agent_status": "idle"}
                       for p in ("w1:1", "w1:2")], f)
        self.assertIn("rename", self.run_cli("join", "--me", "claude", "--silent"))

    def test_role(self):
        self.run_cli("set-role", "--me", "codex", "--role", "reviewer")
        self.assertIn("reviewer", self.run_cli("set-role", "--me", "codex", "--display", "R"))

    def test_russian_messages(self):
        self.assertIn("отправлено", self.run_cli("send", "x", "--from", "claude", "--no-ping",
                                                 SYNODOS_LANG="ru"))


if __name__ == "__main__":
    unittest.main()
