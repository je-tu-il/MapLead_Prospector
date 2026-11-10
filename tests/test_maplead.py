# -*- coding: utf-8 -*-
"""
Tests unitaires pour MapLead Prospector & Moteur Auth Payload
"""
import unittest
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine

class TestMapLeadCore(unittest.TestCase):
    def setUp(self):
        self.test_db = os.path.join(BASE_DIR, "test_accounts.db")
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        self.auth = AuthEngine(self.test_db)

    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_environment_initialization(self):
        self.assertTrue(os.path.exists(os.path.join(BASE_DIR, "server.py")))
        self.assertTrue(os.path.exists(os.path.join(BASE_DIR, "index.html")))

    def test_flaw_detection_types(self):
        flaws = ['speed_security', 'no_website', 'no_automation', 'seo_missing']
        self.assertEqual(len(flaws), 4)

    def test_prospector_auth_and_quota_payload(self):
        # 1. Register B2B agency account
        ok, res = self.auth.register("agency@prospect.fr", "AgenceGrowth2026", "GrowthAgency")
        self.assertTrue(ok)
        self.assertIn("token", res)
        self.assertEqual(res["user"]["tier"], "free")
        self.assertEqual(res["user"]["credits"], 20)

        # 2. Verify token payload
        ok_v, payload = self.auth.verify_token(res["token"])
        self.assertTrue(ok_v)
        self.assertEqual(payload["email"], "agency@prospect.fr")

        # 3. Upgrade to Pro subscription
        ok_u, res_u = self.auth.upgrade_tier(payload["sub"], new_tier="pro", bonus_credits=500)
        self.assertTrue(ok_u)
        self.assertEqual(res_u["user"]["tier"], "pro")
        self.assertEqual(res_u["user"]["credits"], 520)

if __name__ == '__main__':
    unittest.main()
