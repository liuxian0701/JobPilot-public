"""Run against a live JobPilot server with JOBPILOT_TEST_URL set to its local URL."""
import os
import unittest

import requests


@unittest.skipUnless(os.getenv("JOBPILOT_TEST_URL"), "请指定已启动的真实 JobPilot 服务")
class LiveConversationMemory(unittest.TestCase):
    def setUp(self):
        self.url = os.environ["JOBPILOT_TEST_URL"].rstrip("/")
        self.sid = None
        self.http = requests.Session()
        self.http.auth = ("jobpilot", os.environ["JOBPILOT_LOCAL_PASSWORD"])
        self.addCleanup(self.http.close)

    def ask(self, question):
        response = self.http.post(self.url + "/api/chat", json={
            "question": question, "session_id": self.sid
        }, timeout=240)
        response.raise_for_status()
        turn = response.json()
        if self.sid:
            self.assertEqual(self.sid, turn["session_id"])
        self.sid = turn["session_id"]
        return turn["answer"]

    def tearDown(self):
        if self.sid:
            self.http.delete(self.url + "/api/sessions/" + self.sid, timeout=30).raise_for_status()

    def test_recall_after_history_window(self):
        self.ask("我的目标岗位是测试开发，请只回复收到。")
        for n in (2, 3, 4):
            self.ask(f"请只回答 {n} 加一等于几。")
        self.assertIn("测试开发", self.ask("我之前提到的目标岗位是什么？只回复岗位名称。"))

    def test_pronoun(self):
        self.ask("我准备应聘嵌入式软件工程师，请只回复收到。")
        self.assertIn("嵌入式", self.ask("它具体指什么职位？仅复述岗位名称。"))

    def test_topic_change_and_replacement(self):
        self.ask("我想应聘数据分析师，请只回复收到。")
        self.assertIn("前端", self.ask("临时换个话题讨论前端开发。我们现在讨论的是什么？仅回复岗位名称。"))
        self.assertIn("数据分析", self.ask("我的求职目标仍是什么？只回复岗位名称。"))
        self.ask("我现在决定改投游戏开发工程师，请只回复收到。")
        self.assertIn("游戏开发", self.ask("那我现在的目标是什么？只回复岗位名称。"))


if __name__ == "__main__":
    unittest.main()
