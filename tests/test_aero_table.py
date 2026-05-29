import unittest
from src.aero_table import AeroTable, AeroTableEntry


class TestAeroTableEntry(unittest.TestCase):
    def test_entry_creation(self):
        entry = AeroTableEntry(
            airspeed=10.0,
            alpha=15.0,
            beta=0.0,
            cl=1.450,
            cd=0.180,
            cm=-0.120,
            cl_roll=0.0,
            cn=0.0,
            drag_regen_kw=0.0,
            active_matrix_id="MAT_TRNS_012"
        )
        self.assertEqual(entry.airspeed, 10.0)
        self.assertEqual(entry.active_matrix_id, "MAT_TRNS_012")


class TestAeroTable(unittest.TestCase):
    def setUp(self):
        self.table = AeroTable()
        self.entry1 = AeroTableEntry(
            airspeed=0.0,
            alpha=90.0,
            beta=0.0,
            cl=0.000,
            cd=1.200,
            cm=0.000,
            cl_roll=0.000,
            cn=0.000,
            drag_regen_kw=0.00,
            active_matrix_id="MAT_VTOL_001"
        )
        self.entry2 = AeroTableEntry(
            airspeed=10.0,
            alpha=15.0,
            beta=0.0,
            cl=1.450,
            cd=0.180,
            cm=-0.120,
            cl_roll=0.000,
            cn=0.000,
            drag_regen_kw=0.00,
            active_matrix_id="MAT_TRNS_012"
        )

    def test_add_entry(self):
        self.table.add_entry(self.entry1)
        self.assertEqual(len(self.table.get_all_entries()), 1)

    def test_get_entry_by_id_found(self):
        self.table.add_entry(self.entry1)
        retrieved = self.table.get_entry_by_id("MAT_VTOL_001")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.airspeed, 0.0)

    def test_get_entry_by_id_not_found(self):
        self.table.add_entry(self.entry1)
        retrieved = self.table.get_entry_by_id("NONEXISTENT")
        self.assertIsNone(retrieved)

    def test_get_all_entries(self):
        self.table.add_entry(self.entry1)
        self.table.add_entry(self.entry2)
        entries = self.table.get_all_entries()
        self.assertEqual(len(entries), 2)
        self.assertIn(self.entry1, entries)
        self.assertIn(self.entry2, entries)


if __name__ == '__main__':
    unittest.main()
