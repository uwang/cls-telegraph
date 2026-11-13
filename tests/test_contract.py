import json
import tempfile
import unittest
from pathlib import Path

from collector_contract import (
    CONTRACT_MAX_VERSION,
    CONTRACT_MIN_VERSION,
    SUPPORTED_CAPABILITIES,
    check_contract,
)


class CollectorContractTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.repo = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def write_contract(self, **overrides):
        path = self.repo / ".github/ingest-contract.json"
        path.parent.mkdir(parents=True)
        data = {
            "collector_contract_version": CONTRACT_MIN_VERSION,
            "collector_commit": "a" * 40,
            "collector_required_capabilities": sorted(SUPPORTED_CAPABILITIES),
            **overrides,
        }
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_accepts_supported_contract_and_commit(self):
        self.write_contract()

        result = check_contract(self.repo, "a" * 40)

        self.assertEqual(result["status"], "compatible")
        self.assertEqual(result["errors"], [])

    def test_rejects_future_version_and_missing_capability(self):
        self.write_contract(
            collector_contract_version=CONTRACT_MAX_VERSION + 1,
            collector_required_capabilities=["future-collector-v2"],
        )

        result = check_contract(self.repo)

        self.assertEqual(result["status"], "incompatible")
        self.assertTrue(any("不在支持范围" in error for error in result["errors"]))
        self.assertTrue(any("future-collector-v2" in error for error in result["errors"]))

    def test_rejects_checked_out_commit_mismatch(self):
        self.write_contract()

        result = check_contract(self.repo, "b" * 40)

        self.assertEqual(result["status"], "incompatible")
        self.assertTrue(any("commit 不匹配" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
