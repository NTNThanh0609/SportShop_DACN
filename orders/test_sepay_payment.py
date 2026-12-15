
import hashlib
import hmac
import json
import os
import time
from unittest.mock import patch

from django.test import RequestFactory, SimpleTestCase

from .sepay_payment import (
    get_order_id,
    sepay_webhook,
    verify_signature,
)


TEST_SECRET = "sportshop-test-secret-at-least-32-characters"
TEST_ACCOUNT = "999888777"


@patch.dict(
    os.environ,
    {
        "SEPAY_WEBHOOK_SECRET": TEST_SECRET,
        "SPORTSHOP_BANK_ACCOUNT": TEST_ACCOUNT,
    },
)
class SePayWebhookSecurityTests(SimpleTestCase):

    def setUp(self):
        self.factory = RequestFactory()

    def make_request(
        self,
        payload=None,
        timestamp=None,
        signature=None,
    ):
        if payload is None:
            payload = {
                "id": 900001,
                "accountNumber": TEST_ACCOUNT,
                "transferType": "in",
                "transferAmount": 495000,
                "content": "SPORTSHOP29",
            }

        body = json.dumps(payload).encode("utf-8")

        if timestamp is None:
            timestamp = str(int(time.time()))

        message = timestamp.encode() + b"." + body

        if signature is None:
            signature = "sha256=" + hmac.new(
                TEST_SECRET.encode(),
                message,
                hashlib.sha256,
            ).hexdigest()

        return self.factory.post(
            "/orders/webhooks/sepay/",
            data=body,
            content_type="application/json",
            HTTP_X_SEPAY_TIMESTAMP=timestamp,
            HTTP_X_SEPAY_SIGNATURE=signature,
        )

    # TEST 1: Doc ma don hang
    def test_order_code(self):
        self.assertEqual(
            get_order_id({"content": "SPORTSHOP29"}),
            29,
        )

    # TEST 2: Tu choi nhieu ma don trong mot giao dich
    def test_reject_multiple_order_codes(self):
        self.assertIsNone(
            get_order_id({
                "content": "SPORTSHOP29 SPORTSHOP30",
            })
        )

    # TEST 3: Chap nhan chu ky hop le
    def test_valid_signature(self):
        request = self.make_request()

        self.assertTrue(
            verify_signature(request)
        )

    # TEST 4: Tu choi chu ky gia mao
    def test_invalid_signature(self):
        request = self.make_request(
            signature="sha256=" + "0" * 64
        )

        self.assertFalse(
            verify_signature(request)
        )

    # TEST 5: Tu choi webhook qua han
    def test_expired_timestamp(self):
        expired = str(int(time.time()) - 600)

        request = self.make_request(
            timestamp=expired
        )

        self.assertFalse(
            verify_signature(request)
        )

    # TEST 6: Endpoint tu choi chu ky sai
    def test_webhook_rejects_fake_signature(self):
        request = self.make_request(
            signature="sha256=" + "0" * 64
        )

        response = sepay_webhook(request)

        self.assertEqual(
            response.status_code,
            401,
        )

    # TEST 7: Khong xu ly giao dich chuyen tien ra
    def test_webhook_ignores_outgoing_transfer(self):
        payload = {
            "id": 900002,
            "accountNumber": TEST_ACCOUNT,
            "transferType": "out",
            "transferAmount": 495000,
            "content": "SPORTSHOP29",
        }

        response = sepay_webhook(
            self.make_request(payload)
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertFalse(
            json.loads(response.content)["matched"]
        )

    # TEST 8: Khong chap nhan sai tai khoan nhan
    def test_webhook_rejects_wrong_bank_account(self):
        payload = {
            "id": 900003,
            "accountNumber": "111222333",
            "transferType": "in",
            "transferAmount": 495000,
            "content": "SPORTSHOP29",
        }

        response = sepay_webhook(
            self.make_request(payload)
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertFalse(
            json.loads(response.content)["matched"]
        )

    # TEST 9: Tu choi so tien khong hop le
    def test_webhook_rejects_invalid_amount(self):
        payload = {
            "id": 900004,
            "accountNumber": TEST_ACCOUNT,
            "transferType": "in",
            "transferAmount": "khong_hop_le",
            "content": "SPORTSHOP29",
        }

        response = sepay_webhook(
            self.make_request(payload)
        )

        self.assertEqual(
            response.status_code,
            400,
        )
