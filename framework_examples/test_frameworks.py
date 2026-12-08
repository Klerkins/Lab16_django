import unittest
from fastapi.testclient import TestClient
from framework_examples.fastapi_app import app as fastapi_app
from framework_examples.flask_app import app as flask_app


class FrameworksComparisonTests(unittest.TestCase):
    def setUp(self):
        self.flask_client = flask_app.test_client()
        self.fastapi_client = TestClient(fastapi_app)

    def test_devices_list_and_detail_match(self):
        r_flask_list = self.flask_client.get("/devices")
        r_fast_list = self.fastapi_client.get("/devices")
        self.assertEqual(r_flask_list.status_code, 200)
        self.assertEqual(r_fast_list.status_code, 200)
        self.assertEqual(r_flask_list.get_json(), r_fast_list.json())

        r_flask_one = self.flask_client.get("/devices/1")
        r_fast_one = self.fastapi_client.get("/devices/1")
        self.assertEqual(r_flask_one.status_code, 200)
        self.assertEqual(r_fast_one.status_code, 200)
        self.assertEqual(r_flask_one.get_json(), r_fast_one.json())

    def test_missing_and_invalid_id_contracts(self):
        self.assertEqual(self.flask_client.get("/devices/999").status_code, 404)
        self.assertEqual(self.fastapi_client.get("/devices/999").status_code, 404)

        self.assertEqual(self.flask_client.get("/devices/wrong").status_code, 404)
        self.assertEqual(self.fastapi_client.get("/devices/wrong").status_code, 422)

    def test_method_not_allowed_and_openapi(self):
        self.assertEqual(self.flask_client.post("/devices").status_code, 405)
        self.assertEqual(self.fastapi_client.post("/devices").status_code, 405)

        r_docs = self.fastapi_client.get("/docs")
        r_schema = self.fastapi_client.get("/openapi.json")
        self.assertEqual(r_docs.status_code, 200)
        self.assertEqual(r_schema.status_code, 200)
        self.assertIn("/devices/{device_id}", r_schema.json()["paths"])