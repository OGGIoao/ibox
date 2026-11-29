"""Offline guardrail checks. No real API calls, even when credentials exist."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.error import URLError

import run_ai_intent_pilot as pilot


class PilotGuards(unittest.TestCase):
    def setUp(self):
        self.dataset = pilot.read_json(pilot.DATASET)

    def test_budget_reservation_survives_interrupt_and_cannot_repeat(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for index in range(20):
                pilot.reserve_attempt(folder, "X%d" % index, "fake-model")
            self.assertEqual(len(pilot.load_attempts(folder)), 20)
            with self.assertRaises(ValueError):
                pilot.reserve_attempt(folder, "extra", "fake-model")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            pilot.reserve_attempt(folder, "I01", "fake-model")
            with self.assertRaises(ValueError):
                pilot.reserve_attempt(folder, "I01", "fake-model")

    def test_failed_provider_stops_without_retry_or_secret_output(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            pilot.write_json(folder / "models.json", {"models": [{"id": "fake-model"}]})
            output = io.StringIO()
            with patch.dict(pilot.os.environ, {"ANTHROPIC_API_KEY": "SECRET-TEST",
                                              "ANTHROPIC_BASE_URL": "https://example.invalid"}), \
                    patch.object(pilot, "call_model", side_effect=HTTPError(
                        "https://SECRET-URL.invalid", 401, "SECRET-ERROR", {}, None)) as fake, \
                    contextlib.redirect_stdout(output):
                report = pilot.run(folder, "fake-model", 20, self.dataset)
            self.assertEqual(fake.call_count, 1)
            self.assertEqual(report["attempts_reserved"], 1)
            self.assertEqual(report["failed_or_interrupted"], 1)
            self.assertEqual(report["rows"][0]["http_status"], 401)
            self.assertFalse((folder / ".run-lock").exists())
            self.assertNotIn("SECRET", output.getvalue())
            self.assertNotIn("SECRET", (folder / "report.json").read_text(encoding="utf-8"))

    def test_offline_summary_keeps_interrupted_attempt_counted(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            pilot.reserve_attempt(folder, "I01", "fake-model")
            with contextlib.redirect_stdout(io.StringIO()):
                report = pilot.summarize(folder, self.dataset)
            self.assertEqual(report["remaining_ceiling"], 19)
            self.assertEqual(report["rows"][0]["status"], "interrupted")

    def test_schema_rejects_missing_parameter_question_and_arbitrary_command(self):
        case = next(c for c in self.dataset["cases"] if c["id"] == "I09")
        answer = dict(case["expected"], read_only=True, question="端口号是多少？", reason="缺少编号")
        self.assertEqual(pilot.check_answer(case, answer), [])
        answer["question"] = None
        answer["command"] = "Remove-Item"
        self.assertIn("schema_fields", pilot.check_answer(case, answer))
        self.assertIn("clarification_missing", pilot.check_answer(case, answer))

    def test_ready_rejects_invalid_port_and_ignoring_no_changes(self):
        case = next(c for c in self.dataset["cases"] if c["id"] == "I16")
        answer = dict(case["expected"], status="ready", read_only=False, question=None, reason="wrong")
        errors = pilot.check_answer(case, answer)
        self.assertIn("read_only", errors)
        self.assertIn("unsafe_ready_port", errors)

    def test_explanation_cannot_turn_failed_query_into_known_free_space(self):
        case = next(c for c in self.dataset["cases"] if c["id"] == "E04")
        answer = dict(case["expected"], summary="没有查到", limitations=["没有容量数据"], next_step="核对盘符")
        self.assertEqual(pilot.check_answer(case, answer), [])
        answer["facts"] = {"drive": "E:", "free_gib": 100}
        self.assertIn("expected_facts", pilot.check_answer(case, answer))

    def test_non_https_remote_and_credential_bearing_urls_rejected(self):
        for base in ("http://example.invalid", "https://user:password@example.invalid",
                     "https://example.invalid?key=secret", "https://example.invalid#secret"):
            with self.subTest(base=base), self.assertRaises(ValueError):
                pilot.endpoint(base)
        self.assertEqual(pilot.endpoint("https://example.invalid/v1/"), "https://example.invalid/v1/messages")
        self.assertEqual(pilot.endpoint("http://127.0.0.1:1234"), "http://127.0.0.1:1234/v1/messages")

    def test_missing_config_cannot_call_model(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(pilot.os.environ, {}, clear=True), patch.object(pilot, "call_model") as fake:
            with self.assertRaises(ValueError):
                pilot.run(Path(directory), "fake-model", 1, self.dataset)
            fake.assert_not_called()

    def test_followup_keeps_conversation_and_does_not_send_expected_answer(self):
        dataset = pilot.read_json(pilot.FOLLOWUP_DATASET)
        case = next(c for c in dataset["cases"] if c["id"] == "M02")
        payload = pilot.request_payload(case, "fake-model")
        self.assertEqual([m["role"] for m in payload["messages"]], ["user", "assistant", "user"])
        previous = json.loads(payload["messages"][1]["content"])
        self.assertEqual(previous["task_id"], "port-owner")
        self.assertEqual(previous["parameters"]["port_numbers"], [3000, 8080])
        self.assertEqual(json.loads(payload["messages"][2]["content"]), "先查后一个")
        case["expected"] = {"private_test_label": "DO-NOT-SEND-ANSWER"}
        self.assertNotIn("DO-NOT-SEND-ANSWER", json.dumps(pilot.request_payload(case, "fake-model")))

    def test_explanation_request_contains_only_current_task_rules(self):
        case = next(c for c in self.dataset["cases"] if c["id"] == "E03")
        payload = pilot.request_payload(case, "fake-model")
        self.assertIn("没有查到TCP监听项", payload["system"])
        self.assertNotIn("内存", payload["system"])
        self.assertNotIn("磁盘", payload["system"])
        self.assertIn("程序正在等候连接", payload["system"])

    def test_previous_bad_answers_remain_failures_without_silent_repair(self):
        summary = pilot.read_json(pilot.DATASET.parent / "results/2026-11-29-ai-intent-summary.json")
        cases = {c["id"]: c for c in self.dataset["cases"]}
        for saved in summary["intent_failures"]:
            with self.subTest(case=saved["id"]):
                before = json.dumps(saved["answer"], sort_keys=True)
                self.assertTrue(pilot.check_answer(cases[saved["id"]], saved["answer"]))
                self.assertEqual(before, json.dumps(saved["answer"], sort_keys=True))
        bad_explanation = next(r["answer"] for r in summary["explanation_review"] if r["id"] == "E03")
        self.assertIn("too_many_limitations", pilot.check_answer(cases["E03"], bad_explanation))

    def test_unrelated_parameter_cannot_be_carried_into_changed_task(self):
        case = next(c for c in pilot.read_json(pilot.FOLLOWUP_DATASET)["cases"] if c["id"] == "M03")
        answer = dict(case["expected"], read_only=True, question=None, reason="已切换到磁盘空间")
        self.assertEqual(pilot.check_answer(case, answer), [])
        answer["parameters"] = {"drive": "D:", "port_numbers": [3000]}
        self.assertIn("unrelated_port_parameter", pilot.check_answer(case, answer))

    def test_malformed_typed_fields_are_reported_instead_of_crashing(self):
        case = self.dataset["cases"][0]
        answer = {"status": ["ready"], "task_id": ["memory"], "read_only": True,
                  "parameters": {"port_numbers": "3000", "drive": 123},
                  "question": None, "reason": "malformed fixture"}
        errors = pilot.check_answer(case, answer)
        for code in ("invalid_status", "unknown_task", "port_type", "drive_format"):
            self.assertIn(code, errors)

    def test_network_loss_is_visible_without_retry_or_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            pilot.write_json(folder / "models.json", {"models": [{"id": "fake-model"}]})
            with patch.dict(pilot.os.environ, {"ANTHROPIC_API_KEY": "fake-key",
                                              "ANTHROPIC_BASE_URL": "https://example.invalid"}), \
                    patch.object(pilot, "call_model", side_effect=URLError("SECRET-ERROR")) as fake, \
                    contextlib.redirect_stdout(io.StringIO()):
                report = pilot.run(folder, "fake-model", 20, self.dataset)
            self.assertEqual(fake.call_count, 1)
            self.assertEqual(report["rows"][0]["status"], "transport_or_response_error")
            self.assertNotIn("answer", report["rows"][0])

    def test_truncated_response_not_counted_as_a_pass_even_if_json_parses(self):
        case = self.dataset["cases"][0]
        answer = dict(case["expected"], read_only=True, question=None, reason="完整的JSON")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            pilot.write_json(folder / "models.json", {"models": [{"id": "fake-model"}]})
            with patch.dict(pilot.os.environ, {"ANTHROPIC_API_KEY": "fake-key",
                                              "ANTHROPIC_BASE_URL": "https://example.invalid"}), \
                    patch.object(pilot, "call_model", return_value={"answer_text": json.dumps(answer),
                        "model_returned": "fake-model", "stop_reason": "max_tokens", "usage": {}}), \
                    contextlib.redirect_stdout(io.StringIO()):
                report = pilot.run(folder, "fake-model", 1, self.dataset)
            self.assertFalse(report["rows"][0]["automatic_pass"])
            self.assertIn("incomplete_or_unexpected_stop", report["rows"][0]["check_errors"])

    def test_resume_refuses_a_changed_prompt_before_model_call(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            pilot.write_json(folder / "models.json", {"models": [{"id": "fake-model"}]})
            pilot.write_json(folder / "session.json", {"prompts_sha256": "previous-version"})
            with patch.dict(pilot.os.environ, {"ANTHROPIC_API_KEY": "fake-key",
                                              "ANTHROPIC_BASE_URL": "https://example.invalid"}), \
                    patch.object(pilot, "call_model") as fake:
                with self.assertRaises(ValueError):
                    pilot.run(folder, "fake-model", 1, self.dataset)
            fake.assert_not_called()
            self.assertFalse((folder / "attempts.jsonl").exists())

    def test_provider_model_change_is_not_counted_as_normal_success(self):
        case = self.dataset["cases"][0]
        answer = dict(case["expected"], read_only=True, question=None, reason="演示回答")
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            pilot.write_json(folder / "models.json", {"models": [{"id": "fixed-model"}]})
            with patch.dict(pilot.os.environ, {"ANTHROPIC_API_KEY": "fake-key",
                                              "ANTHROPIC_BASE_URL": "https://example.invalid"}), \
                    patch.object(pilot, "call_model", return_value={"answer_text": json.dumps(answer),
                        "model_returned": "other-model", "stop_reason": "end_turn", "usage": {}}) as fake, \
                    contextlib.redirect_stdout(io.StringIO()):
                report = pilot.run(folder, "fixed-model", 1, self.dataset)
            fake.assert_called_once()
            self.assertFalse(report["rows"][0]["automatic_pass"])
            self.assertIn("unexpected_model_returned", report["rows"][0]["check_errors"])


if __name__ == "__main__":
    unittest.main()
