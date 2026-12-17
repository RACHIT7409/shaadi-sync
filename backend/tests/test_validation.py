"""Twenty tests; runnable with pytest or the standard unittest runner."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common.validation import MAX_BYTES, MAX_GUESTS, validate_event, validate_guest_csv, validate_tables

HEADER = "name,group,elderly,wheelchair,keep_apart\n"
GOOD = HEADER + "Asha,Family,yes,no,Ravi\nRavi,Friends,no,yes,\n"
TABLE = {"name": "Table 1", "capacity": 4, "warm": True, "accessible": True}


class ValidatorTests(unittest.TestCase):
    def assert_error(self, result, code, row=None, column=None):
        self.assertFalse(result.ok)
        self.assertIsNone(result.data)
        matching = [e for e in result.errors if e.code == code]
        self.assertTrue(matching, (code, result.errors))
        if row is not None:
            self.assertTrue(any(e.row == row for e in matching))
        if column is not None:
            self.assertTrue(any(e.column == column for e in matching))

    def test_valid_and_symmetric(self):
        result = validate_guest_csv(GOOD)
        self.assertTrue(result.ok)
        a, b = result.data
        self.assertEqual(a.keep_apart, [b.guest_id])
        self.assertEqual(b.keep_apart, [a.guest_id])
        self.assertTrue(b.wheelchair)
        self.assertTrue(a.elderly)

    def test_empty_file(self):
        for raw in ("", b"", " \n", b"\xef\xbb\xbf"):
            with self.subTest(raw=raw):
                self.assert_error(validate_guest_csv(raw), "empty_file")

    def test_header_only(self):
        self.assert_error(validate_guest_csv(HEADER + "\n"), "no_guests")

    def test_missing_column(self):
        self.assert_error(validate_guest_csv("name,elderly,wheelchair,keep_apart\n"), "missing_column", 1, "group")

    def test_unknown_and_duplicate_columns(self):
        self.assert_error(validate_guest_csv(HEADER.rstrip() + ",extra\n"), "unknown_column", 1, "extra")
        self.assert_error(validate_guest_csv(HEADER.rstrip() + ",Name\n"), "duplicate_column", 1)

    def test_excel_bom(self):
        self.assertTrue(validate_guest_csv(GOOD.encode("utf-8-sig")).ok)

    def test_extra_spaces_and_header_case(self):
        data = " Name , Group , Elderly , Wheelchair , Keep_Apart \n Asha  , Family , YES , NO , \n"
        result = validate_guest_csv(data)
        self.assertTrue(result.ok)
        self.assertEqual(result.data[0].name, "Asha")
        self.assertEqual(result.data[0].group, "Family")

    def test_hindi_names(self):
        result = validate_guest_csv(HEADER + "आशा,परिवार,yes,no,रवि\nरवि,दोस्त,no,no,\n")
        self.assertTrue(result.ok)
        self.assertEqual(result.data[0].name, "आशा")
        self.assertEqual(result.data[0].keep_apart, [result.data[1].guest_id])

    def test_invalid_boolean_with_context(self):
        result = validate_guest_csv(HEADER + "Asha,Family,maybe,no,\n")
        self.assert_error(result, "invalid_boolean", 2, "elderly")

    def test_empty_name_and_wrong_width(self):
        self.assert_error(validate_guest_csv(HEADER + ",Family,yes,no,\n"), "required", 2, "name")
        self.assert_error(validate_guest_csv(HEADER + "Asha,Family,yes\n"), "wrong_column_count", 2)

    def test_too_many_rows_and_exact_limit(self):
        text = HEADER + "".join(f"Guest {i},Family,no,no,\n" for i in range(MAX_GUESTS))
        self.assertTrue(validate_guest_csv(text).ok)
        self.assert_error(validate_guest_csv(text + "Extra,Family,no,no,\n"), "too_many_rows")

    def test_file_size(self):
        self.assert_error(validate_guest_csv(b"x" * (MAX_BYTES + 1)), "file_too_large")

    def test_non_utf8_and_bad_csv(self):
        self.assert_error(validate_guest_csv(b"\xff"), "invalid_encoding")
        self.assert_error(validate_guest_csv(HEADER + '"Unclosed,Family,no,no,\n'), "invalid_csv")

    def test_duplicate_names_and_ids(self):
        self.assert_error(validate_guest_csv(HEADER + "Asha,A,no,no,\n asha ,B,no,no,\n"), "duplicate_name")
        duplicate_ids = HEADER.rstrip() + ",guest_id\nAsha,A,no,no,,G1\nRavi,B,no,no,,g1\n"
        self.assert_error(validate_guest_csv(duplicate_ids), "duplicate_id", 3, "guest_id")

    def test_unknown_keep_apart(self):
        self.assert_error(validate_guest_csv(HEADER + "Asha,A,no,no,Ravi\n"), "unknown_guest", 2, "keep_apart")

    def test_self_keep_apart(self):
        self.assert_error(validate_guest_csv(HEADER + "Asha,A,no,no, ASHA\n"), "self_reference", 2, "keep_apart")

    def test_ambiguous_keep_apart(self):
        text = HEADER + "Asha,A,no,no,Ravi\nRavi,B,no,no,\n ravi ,C,no,no,\n"
        self.assert_error(validate_guest_csv(text), "ambiguous_guest", 2, "keep_apart")

    def test_valid_tables_and_event(self):
        result = validate_event("E1", "Winter wedding", GOOD, json.dumps([TABLE]))
        self.assertTrue(result.ok)
        self.assertEqual(result.data.tables[0].capacity, 4)
        self.assertEqual(len(result.to_dict()["data"]["guests"]), 2)

    def test_invalid_table_and_capacity(self):
        self.assert_error(validate_tables([]), "empty_tables")
        self.assert_error(validate_tables([{**TABLE, "capacity": 0}]), "invalid_capacity")
        self.assert_error(validate_tables([{**TABLE, "capacity": True}]), "invalid_capacity")
        self.assert_error(validate_tables([{**TABLE, "accessible": "maybe"}]), "invalid_boolean")
        self.assert_error(validate_tables([{**TABLE, "table_id": "T1"}, {**TABLE, "table_id": "t1"}]), "duplicate_id")

    def test_no_partial_data_and_event_capacity(self):
        self.assert_error(validate_event("E1", "Wedding", GOOD, [{**TABLE, "capacity": 1}]), "insufficient_capacity")
        self.assert_error(validate_event("E1", "Wedding", GOOD, [{**TABLE, "accessible": False}]), "insufficient_accessible_seats")
        self.assert_error(validate_event("E1", "Wedding", HEADER + "Asha,A,no,no,Unknown\n", [TABLE]), "unknown_guest")
