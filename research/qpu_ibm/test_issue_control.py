import unittest
from issue_control import admit, OWNER_ID, REPOSITORY, DISCOVER, PHYSICAL, USAGE

from read_usage import filtered_usage

class UsageTest(unittest.TestCase):
    def test_minimized(self):
        self.assertEqual(filtered_usage({"instance_id":"private","token":"private","usage_remaining_seconds":12,"usage_consumed_ru":0.2,"usage_limit_reached":False}),{"usage_remaining_seconds":12,"usage_consumed_ru":0.2,"usage_limit_reached":False})
    def test_invalid(self):
        self.assertEqual(filtered_usage({"usage_remaining_seconds":float("nan"),"usage_consumed_seconds":-1,"usage_limit_seconds":True}),{})
        with self.assertRaises(ValueError):filtered_usage([])

class GateTest(unittest.TestCase):
    def call(self, title=DISCOVER, author=OWNER_ID, sender=OWNER_ID, action="opened",
             actor_id=OWNER_ID, repository=REPOSITORY, ref="refs/heads/main",
             attempt=1, pr=False):
        issue={"title":title,"user":{"id":author}}
        if pr:
            issue["pull_request"]={}
        return admit({"issue":issue,"sender":{"id":sender},"action":action},
                     actor_id=actor_id, repository=repository, ref=ref, attempt=attempt)
    def test_discovery(self):
        self.assertEqual(self.call(),("discover",""))
    def test_usage(self):
        self.assertEqual(self.call(USAGE),("usage",""))
        self.assertEqual(self.call(USAGE,author=1),("none",""))
        self.assertEqual(self.call(USAGE,attempt=2),("none",""))
    def test_physical_allowlist(self):
        for title, backend in PHYSICAL.items():
            self.assertEqual(self.call(title),("physical",backend))
    def test_rejections(self):
        for kw in ({"author":1},{"sender":1},{"actor_id":1},{"action":"edited"},
                   {"action":"reopened"},{"ref":"refs/heads/other"},{"attempt":2},
                   {"repository":"attacker/ketary"},{"pr":True},
                   {"title":"[QPU] BELL ibm_fez"},{"title":"[QPU] BELL other QUOTA-ACK"},
                   {"title":"[QPU] DISCOVER; echo secret"},{"title":"[qpu] discover"}):
            with self.subTest(kw=kw):
                self.assertEqual(self.call(**kw),("none",""))

if __name__ == "__main__":
    unittest.main()
