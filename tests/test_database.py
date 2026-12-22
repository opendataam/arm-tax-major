import csv
import unittest

import duckdb

from arm_tax_major import config, display, licences, reference, register, translations
from arm_tax_major.utils import read_json

ARMENIAN = "[Ա-֏]"


def database_is_built() -> bool:
    # A Git LFS pointer is a text file of about 130 bytes.
    return config.DUCKDB_PATH.exists() and config.DUCKDB_PATH.stat().st_size > 1024 * 1024


@unittest.skipUnless(database_is_built(), "data/arm_tax_major.duckdb is missing; run `make build` or `git lfs pull`")
class DatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
        cls.addClassCleanup(cls.connection.close)

    def query(self, sql: str) -> list[tuple]:
        return self.connection.execute(sql).fetchall()

    def test_no_failed_quality_checks(self):
        self.assertEqual(self.query("SELECT * FROM qc_summary WHERE status = 'ERROR'"), [])

    def test_every_catalogued_file_is_loaded(self):
        catalogued = {record["file_id"] for record in read_json(config.CATALOG_DIR / "files.json")}
        loaded = {file_id for (file_id,) in self.query("SELECT file_id FROM meta_file")}
        self.assertEqual(loaded, catalogued)

    def test_workbooks_have_sheets_and_documents_do_not(self):
        rows = self.query("""
            SELECT f.file_id, f.ext, count(s.sheet_index)
            FROM meta_file f LEFT JOIN meta_sheet s USING (file_id)
            GROUP BY ALL
            HAVING (f.ext IN ('xlsx', 'xlsm', 'xls')) <> (count(s.sheet_index) > 0)
        """)
        self.assertEqual(rows, [])

    def test_raw_only_sheets_keep_their_cells(self):
        rows = self.query("""
            SELECT s.file_id, s.sheet_index FROM meta_sheet s
            WHERE s.parse_status = 'raw_only'
              AND NOT EXISTS (SELECT 1 FROM raw_cell c WHERE c.file_id = s.file_id AND c.sheet_index = s.sheet_index)
        """)
        self.assertEqual(rows, [])

    def test_cell_types_use_one_vocabulary(self):
        types = {cell_type for (cell_type,) in self.query("SELECT DISTINCT cell_type FROM raw_cell")}
        self.assertLessEqual(types, {"text", "number", "date", "boolean", "error", "empty"})
        self.assertIn("date", types)

    def test_merged_ranges_are_inside_their_sheets(self):
        (ranges, orphans), = self.query("""
            SELECT count(*), count(*) FILTER (WHERE s.file_id IS NULL OR first_row > last_row OR first_col > last_col)
            FROM raw_merged_range m LEFT JOIN meta_sheet s USING (file_id, sheet_index)
        """)
        self.assertGreater(ranges, 0)
        self.assertEqual(orphans, 0)

    def test_raw_dates_have_no_float_artifacts(self):
        rows = self.query("""
            SELECT declaration_date_raw FROM mining_tax_payment WHERE declaration_date_raw LIKE '%.0'
            UNION ALL SELECT inspection_date_raw FROM mining_tax_payment WHERE inspection_date_raw LIKE '%.0'
            UNION ALL SELECT event_date_raw FROM inspection_event WHERE event_date_raw LIKE '%.0'
        """)
        self.assertEqual(rows, [])

    def test_list_attributes_are_not_notes(self):
        (entries,), = self.query("SELECT count(*) FROM list_entry WHERE legal_form_hy IS NOT NULL AND taxpayer_status_hy IS NOT NULL")
        self.assertGreater(entries, 900)
        self.assertEqual(self.query("""
            SELECT count(*) FROM source_note n JOIN list_entry e USING (file_id, sheet_index, row_num)
            WHERE n.note_hy IN (e.legal_form_hy, e.taxpayer_status_hy)
        """), [(0,)])
        self.assertEqual(self.query("SELECT count(*) FROM list_entry WHERE legal_form_hy IS NOT NULL AND (legal_form_en IS NULL OR legal_form_ru IS NULL)"), [(0,)])

    def test_hidden_sheets_are_flagged_in_mining_views(self):
        hidden = set(self.query("""
            SELECT file_id, sheet_index FROM meta_sheet JOIN mining_report USING (file_id, sheet_index) WHERE sheet_state <> 'visible'
        """))
        for view in ("v_mining_report", "v_mining_tax_payment"):
            with self.subTest(view=view):
                self.assertEqual(set(self.query(f"SELECT DISTINCT file_id, sheet_index FROM {view} WHERE sheet_state <> 'visible'")), hidden)
        self.assertEqual(self.query("SELECT count(*) FROM v_mining_tax_payment WHERE sheet_state IS NULL"), [(0,)])

    def test_translations_hold_no_armenian_letters(self):
        self.assertEqual(self.query(f"SELECT hy FROM translation WHERE regexp_matches(en, '{ARMENIAN}') OR regexp_matches(ru, '{ARMENIAN}')"), [])

    def test_mining_latest_views_use_one_workbook_per_year(self):
        for view in ("v_mining_tax_payment_latest", "v_mining_state_duty_latest"):
            with self.subTest(view=view):
                self.assertEqual(self.query(f"SELECT reference_year FROM {view} GROUP BY 1 HAVING count(DISTINCT file_id) <> 1"), [])

    def test_mining_payments_2022_are_not_doubled(self):
        (latest, every_edition, files), = self.query("""
            SELECT (SELECT sum(paid_amount) FROM v_mining_tax_payment_latest WHERE reference_year = 2022),
                   sum(paid_amount), count(DISTINCT file_id)
            FROM v_mining_tax_payment WHERE reference_year = 2022
        """)
        self.assertEqual(files, 2, "SRC published two workbooks for 2022")
        self.assertAlmostEqual(latest / every_edition, 0.5, places=3)
        (preferred,), = self.query("SELECT DISTINCT file_id FROM v_mining_tax_payment_latest WHERE reference_year = 2022")
        self.assertEqual(preferred, "1359_d8a907eeebf7d614")

    def test_major_latest_has_one_thousand_rows_per_period(self):
        rows = self.query("""
            SELECT reference_year, reference_month FROM v_major_taxpayer_latest
            GROUP BY ALL HAVING count(*) <> 1000 OR count(DISTINCT file_id) <> 1
        """)
        self.assertEqual(rows, [])

    def test_locations_are_fully_transliterated(self):
        rows = self.query(f"""
            SELECT name_hy FROM dim_location
            WHERE regexp_matches(name_en, '{ARMENIAN}') OR regexp_matches(name_ru, '{ARMENIAN}')
        """)
        self.assertEqual(rows, [])
        self.assertEqual(self.query("SELECT DISTINCT location_en, location_ru FROM v_list_entry WHERE location_hy = 'Երևան'"),
                         [("Yerevan", "Ереван")])

    def test_registry_sheets_are_parsed_row_for_row(self):
        sheets = self.query("""
            SELECT s.file_id, s.source_rows, s.parsed_rows, s.parse_status,
                   (SELECT count(*) FROM registry_entry e WHERE e.file_id = s.file_id AND e.sheet_index = s.sheet_index)
            FROM meta_sheet s JOIN meta_file f USING (file_id)
            WHERE f.family IN ('microenterprise', 'deregistration', 'cash_register_deregistration', 'liquidated_taxpayers')
        """)
        self.assertTrue(sheets)
        for file_id, source_rows, parsed_rows, parse_status, entries in sheets:
            with self.subTest(file_id=file_id):
                self.assertEqual((parse_status, parsed_rows), ("parsed", entries))
                # Everything below the title and header rows is a registry row.
                self.assertIn(source_rows - entries, range(1, 6))
        self.assertEqual(self.query("SELECT count(*) FROM v_registry_entry"), self.query("SELECT count(*) FROM registry_entry"))

    def test_registry_columns_follow_the_family(self):
        filled = {row[0]: row[1:] for row in self.query("""
            SELECT family, count(legal_form_hy) > 0, count(registration_number) > 0, count(address_hy) > 0,
                   count(cash_register_model) > 0, count(period_start) > 0
            FROM registry_entry GROUP BY family
        """)}
        self.assertEqual(filled, {
            "microenterprise": (True, False, False, False, True),
            "deregistration": (True, True, False, False, False),
            "cash_register_deregistration": (True, False, False, True, False),
            "liquidated_taxpayers": (False, True, True, False, False),
        })

    def test_registry_translations(self):
        self.assertEqual(self.query(f"""
            SELECT count(*) FROM registry_entry
            WHERE (legal_form_hy IS NOT NULL AND (legal_form_en IS NULL OR legal_form_ru IS NULL))
               OR (address_hy IS NOT NULL AND (address_en IS NULL OR address_ru IS NULL))
               OR regexp_matches(coalesce(legal_form_en, '') || coalesce(legal_form_ru, '')
                                 || coalesce(address_en, '') || coalesce(address_ru, ''), '{ARMENIAN}')
        """), [(0,)])
        self.assertEqual(self.query("SELECT DISTINCT address_en FROM registry_entry WHERE address_hy = 'Երևան ԲՈՒԴԱՂՅԱՆ 20'"),
                         [("Yerevan Budaghyan 20",)])

    def test_reviewed_flag_comes_only_from_the_overrides_file(self):
        with translations.OVERRIDES_PATH.open(encoding="utf-8", newline="") as stream:
            overrides = list(csv.DictReader(stream))
        marked = {row["hy"] for row in overrides if row.get("reviewed") == "true"}
        self.assertEqual({row[0] for row in self.query("SELECT hy FROM translation WHERE reviewed")}, marked)
        self.assertEqual(self.query("SELECT count(*) FROM translation WHERE method = 'manual_override'"), [(len(overrides),)])

    def test_taxpayer_dimension_is_keyed_by_tin(self):
        self.assertEqual(self.query("SELECT count(*) FROM dim_taxpayer"), self.query("SELECT count(DISTINCT taxpayer_tin) FROM list_entry"))
        self.assertEqual(self.query("""
            SELECT taxpayer_tin FROM dim_taxpayer_name GROUP BY taxpayer_tin HAVING count(*) FILTER (WHERE is_canonical) <> 1
        """), [])
        self.assertEqual(self.query("""
            SELECT t.taxpayer_tin FROM dim_taxpayer t
            WHERE t.n_spellings <> (SELECT count(*) FROM dim_taxpayer_name n WHERE n.taxpayer_tin = t.taxpayer_tin)
               OR t.n_entries <> (SELECT count(*) FROM list_entry e WHERE e.taxpayer_tin = t.taxpayer_tin)
        """), [])
        # HSBC Bank Armenia was renamed: one taxpayer, the latest spelling is the canonical one.
        self.assertEqual(self.query("SELECT name_hy FROM dim_taxpayer WHERE taxpayer_tin = '02514855'"), [("ԱՐԴՇԻՆԻՆՎԵՍՏԲԱՆԿ",)])
        self.assertIn(("ԷՅՉ-ԷՍ-ԲԻ-ՍԻ ԲԱՆԿ ՀԱՅԱՍՏԱՆ",), self.query("""
            SELECT name_hy FROM dim_taxpayer_name WHERE taxpayer_tin = '02514855' AND NOT is_canonical
        """))

    def test_major_view_keeps_its_columns_and_rows(self):
        columns = [name for (name,) in self.query("""
            SELECT column_name FROM information_schema.columns WHERE table_name = 'v_major_taxpayer' ORDER BY ordinal_position
        """)]
        added = ["taxpayer_name_en", "taxpayer_name_ru", "taxpayer_name_method", "nace_section", "nace_division",
                 "sector_hy", "sector_en", "sector_ru", "sector_basis", "taxpayer_display_en", "taxpayer_display_ru"]
        before = ["entry_id", "file_id", "content_id", "source_order", "reference_year", "reference_month", "is_archive",
                  "is_recalculated", "url", "sheet_index", "row_num", "rank_no", "taxpayer_tin", "taxpayer_name_hy",
                  "location_hy", "location_en", "location_ru", "total_1000_amd", "tax_authority_1000_amd", "customs_1000_amd",
                  "profit_tax_1000_amd", "income_tax_1000_amd", "vat_1000_amd", "excise_tax_1000_amd", "other_taxes_1000_amd",
                  "vat_excise_refund_1000_amd"]
        self.assertEqual(columns, before + added)
        for view in ("v_major_taxpayer", "v_major_taxpayer_latest"):
            with self.subTest(view=view):
                (rows, keys), = self.query(f"SELECT count(*), count(DISTINCT (file_id, sheet_index, row_num)) FROM {view}")
                self.assertEqual(rows, keys)
        self.assertEqual(self.query("SELECT count(*) FROM v_major_taxpayer"),
                         self.query("SELECT count(*) FROM list_entry WHERE family = 'major_taxpayers'"))

    def test_reference_files_follow_the_ranked_taxpayers(self):
        ranked = register.selected_tins(self.connection)
        self.assertEqual(len(ranked), len(set(ranked)))
        self.assertEqual(self.query("SELECT count(*) FROM dim_taxpayer WHERE in_major_ranking"), [(len(ranked),)])
        annual = [tin for (tin,) in self.query(f"""
            SELECT taxpayer_tin FROM v_major_taxpayer_latest
            WHERE reference_year = {register.RANKING_YEAR} AND reference_month = 12 ORDER BY total_1000_amd DESC, taxpayer_tin
        """)]
        self.assertEqual(ranked[:len(annual)], annual)
        # A ranking published later may bring a taxpayer that the files do not hold yet: the build goes on and the
        # coverage checks warn, so the gap is reported and not hidden.
        named = {tin for (tin,) in self.query("SELECT taxpayer_tin FROM reference_taxpayer_name")}
        examined = {tin for (tin,) in self.query("SELECT taxpayer_tin FROM reference_taxpayer_sector")}
        status = dict(self.query("SELECT check_name, status FROM qc_summary WHERE check_name LIKE 'reference_%_coverage'"))
        self.assertEqual(status, {"reference_name_coverage": "OK" if set(ranked) <= named else "WARN",
                                  "reference_sector_coverage": "OK" if set(ranked) <= examined else "WARN"})
        (rows, names_en, names_ru, bases, with_name, with_sector), = self.query("""
            SELECT count(*), count(taxpayer_name_en), count(taxpayer_name_ru), count(sector_basis),
                   count(*) FILTER (WHERE taxpayer_tin IN (SELECT taxpayer_tin FROM reference_taxpayer_name)),
                   count(*) FILTER (WHERE taxpayer_tin IN (SELECT taxpayer_tin FROM reference_taxpayer_sector))
            FROM v_major_taxpayer_latest
        """)
        self.assertEqual((names_en, names_ru, bases), (with_name, with_name, with_sector))
        self.assertGreater(with_name, 0.9 * rows)
        # A taxpayer outside the files stays without a name or a sector instead of getting a guess.
        self.assertEqual(self.query("""
            SELECT count(*) FROM v_major_taxpayer
            WHERE taxpayer_tin NOT IN (SELECT taxpayer_tin FROM reference_taxpayer_name) AND taxpayer_name_en IS NOT NULL
        """), [(0,)])

    def test_reference_rows_mirror_the_files(self):
        names, sectors = reference.read_names(), reference.read_sectors()
        self.assertEqual(set(self.query("SELECT taxpayer_tin, name_en, name_ru, method, reviewed FROM reference_taxpayer_name")),
                         {(row["tin"], row["name_en"], row["name_ru"], row["method"], reference.boolean(row["reviewed"])) for row in names})
        self.assertEqual(
            set(self.query("SELECT taxpayer_tin, coalesce(nace_section, ''), coalesce(nace_division, ''), basis, reviewed FROM reference_taxpayer_sector")),
            {(row["tin"], row["nace_section"], row["nace_division"], row["basis"], reference.boolean(row["reviewed"])) for row in sectors})
        self.assertEqual(self.query("SELECT count(*) FROM dim_sector"), [(21,)])

    def test_reference_names_use_the_right_script(self):
        self.assertEqual(self.query(f"""
            SELECT taxpayer_tin FROM reference_taxpayer_name
            WHERE regexp_matches(name_en || name_ru, '{ARMENIAN}') OR regexp_matches(name_en, '[А-Яа-яЁё]')
        """), [])

    def test_display_names_follow_the_files(self):
        case, overrides = display.read_case(), display.read_overrides()
        names = reference.read_names()
        self.assertEqual(set(overrides) - {row["tin"] for row in names}, set(), "a hand-written display name without a names row")
        expected = {(row["tin"], *display.display_names(row, case, overrides).values()) for row in names}
        self.assertEqual(set(self.query("SELECT taxpayer_tin, display_en, display_ru FROM reference_taxpayer_name")), expected)

    def test_official_names_are_the_printed_ones(self):
        cache, snapshot = register.read_cache(), register.read_snapshot()
        spellings = register.published_spellings(self.connection)
        official = [row for row in reference.read_names() if row["method"] == "official"]
        self.assertTrue(official)
        for row in official:
            with self.subTest(tin=row["tin"]):
                if not row["source_url"].startswith(register.BASE_URL):
                    self.assertIn(row["tin"], licences.by_tin(licences.read_cache()), "an official name outside the State Register needs a licence record")
                    continue
                taxpayer = {"tin": row["tin"], "name_hy": row["name_hy"], "spellings": spellings[row["tin"]]}
                printed = reference.official_row(taxpayer, cache.get(row["tin"]), snapshot.get(row["tin"]))
                if printed is None and "register snapshot" in (row["note"] or ""):
                    # A dated snapshot remains evidence when the live page is ambiguous or lacks a translation.
                    printed = reference.official_row(taxpayer, None, snapshot.get(row["tin"]))
                self.assertIsNotNone(printed, "no register record prints this name in both languages")
                self.assertEqual((row["name_en"], row["name_ru"], row["source_url"]),
                                 (printed["name_en"], printed["name_ru"], printed["source_url"]))

    def test_review_files_follow_the_reference_files(self):
        taxpayers = reference.selected_taxpayers(self.connection, register.RANKING_YEAR, register.ALL_RANKED)
        names = {row["tin"]: row for row in reference.read_names()}
        sectors = {row["tin"]: row for row in reference.read_sectors()}
        for path, fields, expected in (
                (reference.SAMPLE_PATH, reference.SAMPLE_FIELDS, reference.sample_rows(taxpayers, names, sectors)),
                (reference.UNCERTAIN_PATH, reference.UNCERTAIN_FIELDS, reference.uncertain_rows(taxpayers, names, sectors))):
            with self.subTest(file=path.name):
                with path.open(encoding="utf-8", newline="") as stream:
                    stored = list(csv.DictReader(stream))
                self.assertEqual(stored, [{field: str(row[field]) for field in fields} for row in expected])
        self.assertEqual(len(reference.sample_rows(taxpayers, names, sectors)), reference.SAMPLE_TOP + reference.SAMPLE_RANDOM)

    def test_sector_bases_can_be_verified(self):
        mining = {tin for (tin,) in self.query("SELECT DISTINCT taxpayer_tin FROM mining_report")}
        licensed = licences.by_tin(licences.read_cache())
        snapshot = register.read_snapshot()
        sectors = reference.read_sectors()
        for row in sectors:
            with self.subTest(tin=row["tin"]):
                if row["basis"] == "mining_register":
                    self.assertIn(row["tin"], mining)
                    self.assertEqual(row["nace_section"], "B")
                elif row["basis"] == "licence_register":
                    licence = licensed[row["tin"]]
                    self.assertEqual((row["nace_section"], row["nace_division"]), reference.LICENCE_SECTORS[licence["licence_type"]])
                    self.assertEqual(row["source_url"], licence["source_url"])
                elif row["basis"] == "state_register":
                    section, division, code = reference.declared_sector(snapshot[row["tin"]])
                    self.assertEqual(row["nace_section"], section)
                    self.assertIn(row["nace_division"], ("", division))
                    self.assertIn(code, row["note"])
                elif row["basis"] == "name_keyword":
                    (name_hy,), = self.query(f"SELECT name_hy FROM dim_taxpayer WHERE taxpayer_tin = '{row['tin']}'")
                    self.assertEqual(reference.sector_by_keyword(name_hy)[:2], (row["nace_section"], row["nace_division"]))
        # The registers outrank every other basis.
        for row in sectors:
            if row["tin"] in mining:
                self.assertEqual(row["basis"], "mining_register", row["tin"])
            elif row["tin"] in licensed:
                self.assertEqual(row["basis"], "licence_register", row["tin"])


if __name__ == "__main__":
    unittest.main()
