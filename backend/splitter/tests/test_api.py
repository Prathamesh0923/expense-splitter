from rest_framework.test import APITestCase


class ApiTests(APITestCase):
    def setUp(self):
        response = self.post("/api/groups", {"name": "Trip", "members": ["Ana", "Ben", "Cy"]})
        self.assertEqual(response.status_code, 201, response.data)
        self.url = f"/api/groups/{response.data['id']}"
        self.ana, self.ben, self.cy = (m["id"] for m in response.data["members"])

    def post(self, url, data):
        return self.client.post(url, data, format="json")

    def expense(self, amount="90.00", **extra):
        return {
            "description": "Hotel",
            "amount": amount,
            "paid_by": self.ana,
            "split_type": "equal",
            "participants": [{"member": m} for m in (self.ana, self.ben, self.cy)],
            **extra,
        }

    def balances(self):
        return [m["balance"] for m in self.client.get(self.url).data["members"]]

    def test_expense_settle_and_clear(self):
        self.assertEqual(self.post(f"{self.url}/expenses", self.expense()).status_code, 201)
        # A second identical expense checks that grouped sums are not collapsed.
        self.post(f"{self.url}/expenses", self.expense())
        self.assertEqual(self.balances(), ["120.00", "-60.00", "-60.00"])
        for plan in self.client.get(self.url).data["settlements"]:
            self.assertEqual(self.post(f"{self.url}/payments", plan).status_code, 201)
        self.assertEqual(self.balances(), ["0.00", "0.00", "0.00"])
        self.assertEqual(self.client.get(self.url).data["settlements"], [])

    def test_edit_and_delete_expense(self):
        created = self.post(f"{self.url}/expenses", self.expense()).data
        participants = [{"member": self.ben, "value": "100"}]
        response = self.client.put(
            f"{self.url}/expenses/{created['id']}",
            self.expense("10.00", split_type="percentage", participants=participants),
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.balances(), ["10.00", "-10.00", "0.00"])
        self.client.delete(f"{self.url}/expenses/{created['id']}")
        self.assertEqual(self.balances(), ["0.00", "0.00", "0.00"])

    def test_validation(self):
        other = self.post("/api/groups", {"name": "Other", "members": ["Zed"]}).data
        outsider = other["members"][0]["id"]
        bad = [
            self.expense("0"),
            self.expense("1.234"),
            self.expense(paid_by=outsider),
            self.expense(participants=[{"member": outsider}]),
            self.expense(participants=[{"member": self.ana}, {"member": self.ana}]),
            self.expense(participants=[]),
            self.expense(split_type="exact"),
        ]
        for payload in bad:
            with self.subTest(payload=payload):
                self.assertEqual(self.post(f"{self.url}/expenses", payload).status_code, 400)
        self_pay = {"from_member": self.ana, "to_member": self.ana, "amount": "1"}
        self.assertEqual(self.post(f"{self.url}/payments", self_pay).status_code, 400)
        self.assertEqual(self.post(f"{self.url}/members", {"name": "ana"}).status_code, 400)
        form_post = self.client.post("/api/groups", {"name": "x"})  # not JSON
        self.assertEqual(form_post.status_code, 415)

    def test_member_and_group_removal(self):
        self.post(f"{self.url}/expenses", self.expense(participants=[{"member": self.ben}]))
        self.assertEqual(self.client.delete(f"{self.url}/members/{self.ben}").status_code, 409)
        self.assertEqual(self.client.delete(f"{self.url}/members/{self.cy}").status_code, 204)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_csv_export_neutralises_formulas(self):
        self.post(f"{self.url}/expenses", self.expense(description="=1+1"))
        body = self.client.get(f"{self.url}/export.csv").content.decode()
        self.assertIn("date,description,paid_by,amount,Ana,Ben,Cy", body)
        self.assertIn("'=1+1,Ana,90.00,30.00,30.00,30.00", body)
