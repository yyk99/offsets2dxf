"""Tests for table_of_offsets: offset parsing and breadth/height lookup."""

from context import table_of_offsets

import tempfile
import unittest
import os

source_directory = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Test_TableOfOffsets(unittest.TestCase):

    def test_1(self):
        print(table_of_offsets.__version__)
        actual = table_of_offsets.TableOfOffsets()
        self.assertIsNotNone(actual)
        self.assertTrue(actual.verify_triplet("1-2-3"))

    def test_offset2double(self):
        self.assertEqual(1.0, table_of_offsets.TableOfOffsets.offset2double("0-1-0"))
        self.assertEqual(1.0, table_of_offsets.TableOfOffsets.offset2double("0-1"))
        self.assertEqual(12.0, table_of_offsets.TableOfOffsets.offset2double("1-0"))

        self.assertEqual(
            0.1875, table_of_offsets.TableOfOffsets.offset2double("0-0-1+")
        )
        self.assertEqual(
            0.0625, table_of_offsets.TableOfOffsets.offset2double("0-0-1-")
        )

        f = table_of_offsets.TableOfOffsets.offset2double
        self.assertEqual(-7.375, f("-0-7-3"))
        self.assertEqual(-7.4375, f("-0-7-3+"))
        self.assertEqual(-12.0, f("-1-0"))
        self.assertEqual(-0.0625, f("-0-0-1-"))
        with self.assertRaises(Exception):
            f("--0-1")
        with self.assertRaises(Exception):
            f("-")

        with self.assertRaises(Exception):
            table_of_offsets.TableOfOffsets.offset2double("0-0-1--")
        with self.assertRaises(Exception):
            table_of_offsets.TableOfOffsets.offset2double("")
        with self.assertRaises(Exception):
            table_of_offsets.TableOfOffsets.offset2double("a-b-c")

    def test_Model(self):
        actual = table_of_offsets.Model(
            os.path.join(source_directory, "sample_data/offset_table.csv"),
            unit="ftin",
            meta=False,
        )
        self.assertIsNotNone(actual._too)

        stations = actual.station_positions()
        self.assertIs(type(stations), dict)
        self.assertEqual(18, len(stations))

        actual_sheer = actual.loft_sheer()
        # print(sheer)
        # the stations are equally spaced (12 in) in the order of the columns
        expected_sheer = [
            (12, 22.25),
            (24, 20.75),
            (36, 19.875),
            (48, 19.25),
            (60, 19.0),
            (72, 18.875),
            (84, 19.125),
            (96, 19.75),
            (108, 20.625),
            (120, 21.625),
            (132, 23.0),
            (144, 24.75),
            (156, 26.625),
            (168, 28.875),
            (180, 31.25),
            (192, 34.0),
            (204, 36.875),
        ]

        self.assertEqual(17, len(actual_sheer))
        self.assertEqual(expected_sheer, actual_sheer)

        actual_b3 = actual.loft_b3()
        self.assertEqual(13, len(actual_b3))

        actual_bottom, actual_top = actual.drawing_area_vertical_borders()
        self.assertEqual(-120, actual_bottom)
        self.assertEqual(120, actual_top)

    def test_DXF(self):
        # clean up the workspace
        if os.path.exists("test_DXF.dxf"):
            os.remove("test_DXF.dxf")
        self.assertFalse(os.path.exists("test_DXF.dxf"))

        # Test:
        # - create dxf object
        # - close
        # ASSERT: output file is created
        actual_dxf = table_of_offsets.DXF("test_DXF.dxf")
        actual_dxf.close()
        self.assertTrue(os.path.exists("test_DXF.dxf"))

        # - remove output
        os.remove("test_DXF.dxf")
        self.assertFalse(os.path.exists("test_DXF.dxf"))

        # close the object
        # ASSERT: output is not created
        actual_dxf.close()
        self.assertFalse(os.path.exists("test_DXF.dxf"))

    def test_DXF_2(self):
        """Test __exit__ method"""
        # clean up the workspace
        if os.path.exists("test_DXF_2.dxf"):
            os.remove("test_DXF_2.dxf")
        self.assertFalse(os.path.exists("test_DXF_2.dxf"))

        # Test:
        # - create dxf object
        # - call __exit__
        # ASSERT: output file is created
        with table_of_offsets.DXF("test_DXF_2.dxf") as actual_dxf:
            self.assertIs(type(actual_dxf), table_of_offsets.DXF)
            actual_dxf.add_grid_polyline([(0, 0), (10, 10)])

        self.assertTrue(os.path.exists("test_DXF_2.dxf"))


if __name__ == "__main__":
    unittest.main()


class Test_MultiValue(unittest.TestCase):
    def test_offset_to_length(self):
        f = table_of_offsets.offset_to_length
        with self.assertRaises(ValueError):
            f("0-2-0 and 0-3-0", "ftin")  # "error" is the default
        self.assertEqual(2.0, f("0-2-0 and 0-3-0", "ftin", "first"))
        self.assertEqual(2.0, f("0-2-0", "ftin", "first"))  # a plain cell
        self.assertEqual(50.0, f(" 50 and 60 ", "inch", "first"))
        with self.assertRaises(ValueError):
            f("0-2-0", "ftin", "nope")

    def test_model_policy(self):
        """Project 89 Profile Plan at station 16 is "0-3-2 and 0-5-0"; the
        first value is used. (The Profile at station 14, also a two value
        cell, is patched.)"""
        from project89 import Project89

        model = Project89()
        # the plan rows are shifted by base_offset (120 inches)
        self.assertEqual(120.0 + 3.25, model.height_at("16", "Profile Plan"))
        model.set_multi_value_policy("error")
        with self.assertRaises(ValueError):
            model.height_at("16", "Profile Plan")
        with self.assertRaises(ValueError):
            model.set_multi_value_policy("nope")


class Test_Units(unittest.TestCase):
    def test_offset_to_length(self):
        f = table_of_offsets.offset_to_length
        self.assertEqual(22.25, f("1-10-2", "ftin"))
        # only ftin is converted (to inches); a number is in the unit of the table
        self.assertEqual(2.5, f("2.5", "inch"))
        self.assertEqual(2.0, f("2", "ft"))
        self.assertEqual(1270.0, f("1270", "mm"))
        self.assertEqual(127.0, f("127", "cm"))
        self.assertEqual(1.0, f("1", "m"))
        with self.assertRaises(ValueError):
            f("1", "furlong")
        with self.assertRaises(ValueError):
            f("abc", "mm")

    def test_model_unit(self):
        csv = os.path.join(source_directory, "sample_data", "offset_table.csv")
        model = table_of_offsets.Model(csv, unit="ftin", meta=False)
        self.assertEqual("ftin", model.offsets_unit())
        self.assertEqual("inch", model.units())  # ftin is a format: inches
        self.assertEqual(2.0, model.inches(2.0))
        mm = table_of_offsets.Model(csv, unit="mm", meta=False)
        self.assertEqual("mm", mm.units())
        self.assertAlmostEqual(25.4, mm.inches(1.0))  # 1 inch is 25.4 mm
        with self.assertRaises(ValueError):
            table_of_offsets.Model(csv, unit="furlong")


class Test_OutputUnit(unittest.TestCase):
    def draw(self, unit):
        import tempfile

        import ezdxf

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "unit.dxf")
            kwargs = {} if unit is None else {"unit": unit}
            with table_of_offsets.DXF(out, **kwargs) as dxf:
                dxf.add_red_polyline([(0, 0), (10, 20)])
                dxf.text((10, 20), "A")
            doc = ezdxf.readfile(out)
        msp = doc.modelspace()
        poly = [e for e in msp if e.dxftype() == "POLYLINE"][0]
        text = [e for e in msp if e.dxftype() == "TEXT"][0]
        return doc, [tuple(p)[:2] for p in poly.points()], text

    def test_dxf_unit(self):
        import ezdxf.units

        # the default: inches, as given
        doc, pts, text = self.draw(None)
        self.assertEqual(ezdxf.units.IN, doc.units)
        self.assertEqual([(0, 0), (10, 20)], pts)
        self.assertEqual(1.0, text.dxf.height)

        # the coordinates (and the text height) are converted from inches
        doc, pts, text = self.draw("mm")
        self.assertEqual(ezdxf.units.MM, doc.units)
        self.assertAlmostEqual(254.0, pts[1][0])
        self.assertAlmostEqual(508.0, pts[1][1])
        self.assertAlmostEqual(25.4, text.dxf.height)
        self.assertAlmostEqual(254.0, text.dxf.align_point.x)

        doc, pts, _ = self.draw("ft")
        self.assertEqual(ezdxf.units.FT, doc.units)
        self.assertAlmostEqual(10 / 12.0, pts[1][0])

        with self.assertRaises(ValueError):
            table_of_offsets.DXF("x.dxf", unit="ftin")

    def test_unit_is_required(self):
        """the unit is never guessed"""
        csv = os.path.join(source_directory, "sample_data", "offset_table.csv")
        with self.assertRaises(ValueError):
            table_of_offsets.Model(csv, meta=False)
        # the meta data file gives it
        self.assertEqual("ftin", table_of_offsets.Model(csv).offsets_unit())

    def test_source_unit_and_measurement(self):
        import ezdxf

        def draw(unit, source_unit):
            import tempfile

            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "u.dxf")
                with table_of_offsets.DXF(
                    out, unit=unit, source_unit=source_unit
                ) as dxf:
                    dxf.add_red_polyline([(0, 0), (1000, 2000)])
                    dxf.text((0, 0), "A")
                doc = ezdxf.readfile(out)
            msp = doc.modelspace()
            poly = [e for e in msp if e.dxftype() == "POLYLINE"][0]
            text = [e for e in msp if e.dxftype() == "TEXT"][0]
            return doc, [tuple(p)[:2] for p in poly.points()], text

        # mm in, mm out: no conversion; the default text height is 1 inch
        doc, pts, text = draw("mm", "mm")
        self.assertEqual([(0, 0), (1000, 2000)], pts)
        self.assertAlmostEqual(25.4, text.dxf.height)
        self.assertEqual(1, doc.header["$MEASUREMENT"])
        # mm in, inches out
        doc, pts, text = draw("inch", "mm")
        self.assertAlmostEqual(1000 / 25.4, pts[1][0])
        self.assertAlmostEqual(1.0, text.dxf.height)
        self.assertEqual(0, doc.header["$MEASUREMENT"])
        doc, _, _ = draw("ft", "inch")
        self.assertEqual(0, doc.header["$MEASUREMENT"])
        for unit in ("cm", "m"):
            doc, _, _ = draw(unit, "inch")
            self.assertEqual(1, doc.header["$MEASUREMENT"])

    def test_model_output_unit(self):
        csv = os.path.join(source_directory, "sample_data", "offset_table.csv")
        model = table_of_offsets.Model(csv, unit="ftin", meta=False)  # ftin
        self.assertEqual("inch", model.output_unit())  # the same as the input
        model.set_output_unit("mm")
        self.assertEqual("mm", model.output_unit())
        model.set_output_unit(None)
        self.assertEqual("inch", model.output_unit())
        with self.assertRaises(ValueError):
            model.set_output_unit("ftin")

        mm = table_of_offsets.Model(
            os.path.join(
                source_directory,
                "sample_data",
                "a_ferrocement_hull",
                "offset_table.csv",
            ),
            unit="mm",
        )
        self.assertEqual("mm", mm.output_unit())

    def test_script_args(self):
        f = table_of_offsets.parse_script_args
        self.assertIsNone(f([]).output_units)
        self.assertEqual("mm", f(["--output-units", "mm"]).output_units)
        with self.assertRaises(SystemExit):
            f(["--output-units", "furlong"])


class Test_WaterlineBodyPoints(unittest.TestCase):
    """the waterlines that are in the table are always body line points"""

    class Model(table_of_offsets.Model):
        def waterlines_positions(self):
            # "LWL" and 'WL + 6"' are rows of the table, "NOT IN TABLE" is not
            return {"LWL": 0.0, 'WL + 6"': 6.0, "NOT IN TABLE": 99.0}

    def setUp(self):
        csv = os.path.join(source_directory, "sample_data", "offset_table.csv")
        self.model = self.Model(csv, unit="ftin", meta=False)

    def test_waterline_body_points(self):
        self.assertEqual(
            [("LWL", 0.0), ('WL + 6"', 6.0)], self.model.waterline_body_points()
        )

    def test_added_to_every_body_line(self):
        # no body_points given: the body line is made of the waterlines only
        lines = self.model.loft_body_lines([], "raw")
        # LWL at station 18: breadth 3-9-6, height 0
        self.assertIn((45.75, 0.0), lines["18"][0])
        # WL + 6" at station 18: breadth 4-1-1
        self.assertIn((49.125, 6.0), lines["18"][0])
        # and the link from the lowest point to the centerline
        self.assertEqual(3, len(lines["18"][0]))
        self.assertEqual((0.0, 0.0), lines["18"][0][-1])
        no_link = self.model.loft_body_lines([], "raw", keel_link=False)
        self.assertEqual(2, len(no_link["18"][0]))
        # no point at the stations where the cells are empty
        self.assertEqual([], lines["33"])

    def test_waterline_row(self):
        class Renamed(self.Model):
            def waterline_row(self, name):
                return {"LWL": "Sheer"}.get(name, name)

        csv = os.path.join(source_directory, "sample_data", "offset_table.csv")
        # the breadth of "LWL" is taken from the row "Sheer"
        self.assertEqual(
            [("Sheer", 0.0), ('WL + 6"', 6.0)],
            Renamed(csv, unit="ftin", meta=False).waterline_body_points(),
        )


class Test_Diagonals(unittest.TestCase):
    """the diagonals: (y0, x1, y1), the table gives the distance along the
    line from (0, y0)"""

    class Model(table_of_offsets.Model):
        def diagonals_positions(self):
            # a 3-4-5 line: from (0, 10) through (24, 28); "NOT IN TABLE" has
            # no row
            return {"1": (10.0, 24.0, 28.0), "NOT IN TABLE": (0.0, 1.0, 1.0)}

        def diagonal_row(self, name):
            return "Diagonal " + name

    def setUp(self):
        csv = os.path.join(source_directory, "sample_data", "offset_table.csv")
        self.model = self.Model(csv, unit="ftin", meta=False)

    def test_default_has_no_diagonals(self):
        model = table_of_offsets.Model(
            os.path.join(source_directory, "sample_data", "offset_table.csv"),
            unit="ftin",
            meta=False,
        )
        self.assertEqual({}, model.diagonals_positions())
        self.assertEqual([], model.diagonal_body_points())
        self.assertEqual("Diagonal 1", model.diagonal_row("Diagonal 1"))

    def test_diagonal_point(self):
        point = table_of_offsets.DiagonalPoint("row", 10.0, 24.0, 28.0)
        # the direction (24, 18) / 30 = (0.8, 0.6)
        x, y = point.point(10.0)
        self.assertAlmostEqual(8.0, x)
        self.assertAlmostEqual(16.0, y)
        self.assertEqual((0.0, 10.0), point.point(0.0))
        with self.assertRaises(ValueError):
            table_of_offsets.DiagonalPoint("row", 5.0, 0.0, 5.0)

    def test_body_points_of_the_diagonals(self):
        (point,) = self.model.diagonal_body_points()  # the row is in the table
        self.assertEqual("Diagonal 1", point.row)

    def test_body_line_points(self):
        lines = self.model.loft_body_lines([], "raw")
        # station 18: Diagonal 1 is 1-6-2 = 18.25 in
        x, y = 0.8 * 18.25, 10.0 + 0.6 * 18.25
        self.assertEqual(1, len(lines["18"][0]) - 1)  # and the keel link
        self.assertAlmostEqual(x, lines["18"][0][0][0])
        self.assertAlmostEqual(y, lines["18"][0][0][1])
        # the stations without the cell have no point
        self.assertEqual([], lines["33"])

    def test_plan_lines(self):
        """the diagonal in the plan view is below the centerline: y = origin
        - half-breadth of the hull point"""
        lines = self.model.loft_diagonal_plan_lines(origin_y=100.0)
        self.assertEqual(["1"], list(lines))
        positions = self.model.station_positions()
        poly = lines["1"]
        # one point per station that has the cell, in the order of the stations
        cells = [
            s
            for s in positions
            if isinstance(
                self.model._too.loc[self.model.line_to_index("Diagonal 1"), s], str
            )
        ]
        self.assertEqual([positions[s] for s in cells], [x for x, _ in poly])
        # station 18: 18.25 in along the diagonal (0.8, 0.6): half-breadth 14.6
        self.assertIn((positions["18"], 100.0 - 0.8 * 18.25), poly)
        for _, y in poly:
            self.assertLess(y, 100.0)
        # the default origin: 0, as there is one grid_y_origins only
        default = self.model.loft_diagonal_plan_lines()
        self.assertEqual(len(poly), len(default["1"]))
        for (x, y), (x2, y2) in zip(poly, default["1"]):
            self.assertEqual(x, x2)
            self.assertAlmostEqual(y - 100.0, y2)

    def test_segments(self):
        segments = self.model.diagonal_segments(5.0, both=True)
        self.assertEqual(
            {"1": [((5.0, 10.0), (29.0, 28.0)), ((5.0, 10.0), (-19.0, 28.0))]},
            {k: v for k, v in segments.items() if k == "1"},
        )

    def test_segments_extension(self):
        """the diagonal runs ``diagonal_extension()`` beyond the farthest hull
        point (0.8, 0.6 per inch along it)"""
        far = max(
            self.model.offset_to_length(c)
            for c in self.model._too.loc[
                self.model.line_to_index("Diagonal 1"),
                list(self.model.station_positions()),
            ]
            if isinstance(c, str)
        )
        self.model.diagonal_extension = lambda: 3.0
        segments = self.model.diagonal_segments(5.0, both=True)
        (a, b), (c, d) = segments["1"]
        self.assertEqual((5.0, 10.0), a)
        self.assertAlmostEqual(5.0 + 0.8 * (far + 3.0), b[0])
        self.assertAlmostEqual(10.0 + 0.6 * (far + 3.0), b[1])
        self.assertAlmostEqual(5.0 - 0.8 * (far + 3.0), d[0])


class Test_Output(unittest.TestCase):
    def test_output_dir_from_args(self):
        f = table_of_offsets.output_dir_from_args
        # ./out in the current directory by default, whatever it is
        self.assertEqual(os.path.join(os.getcwd(), "out"), f([]))
        self.assertEqual("out", table_of_offsets.DEFAULT_OUT_DIR)
        cwd = os.getcwd()
        try:
            os.chdir(os.path.join(source_directory, "tests"))
            self.assertEqual(os.path.join(source_directory, "tests", "out"), f([]))
        finally:
            os.chdir(cwd)
        self.assertEqual(os.path.abspath("elsewhere"), f(["--out-dir", "elsewhere"]))

    def test_dxf_creates_the_directory(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "new", "sub", "file.dxf")
            with table_of_offsets.DXF(out) as dxf:
                dxf.add_polyline([(0, 0), (1, 1)])
            self.assertTrue(os.path.exists(out))


class Test_BodyLine(unittest.TestCase):
    """breadth_at / height_at / loft_body_line on sample_data/offset_table.csv"""

    def setUp(self):
        self.model = table_of_offsets.Model(
            os.path.join(source_directory, "sample_data", "offset_table.csv"),
            unit="ftin",
            meta=False,
        )

    def test_breadth_at(self):
        # Sheer at station 32 is 1-10-2
        self.assertEqual(22.25, self.model.breadth_at("32", "Sheer"))

    def test_height_at(self):
        # B 1' at station 30 is 0-3-4
        self.assertEqual(3.5, self.model.height_at("30", "B 1'"))

    def test_loft_body_line(self):
        poly = self.model.loft_body_line("30", [("Sheer", "B 1'"), "Rabbet"])
        self.assertEqual([(20.75, 3.5), (0.25, 0.25)], poly)

    def test_errors(self):
        with self.assertRaises(KeyError):
            self.model.breadth_at("32", "nope")
        with self.assertRaises(KeyError):
            self.model.breadth_at("99", "Sheer")
        with self.assertRaises(ValueError):
            self.model.breadth_at("33", "Sheer")  # empty cell


class Test_LoftLineRuns(unittest.TestCase):
    def test_empty_cells_break_the_line(self):
        d = tempfile.mkdtemp()
        csv = os.path.join(d, "t.csv")
        with open(csv, "w") as f:
            f.write("#,A,B,C,D,E,F\nBreadth WL,1,2,,,5,6\nOther,,,,,,7\n")
        with open(os.path.join(d, "t.meta"), "w") as f:
            f.write("[table]\nunit = 'inch'\n[stations]\nspacing = 12\n")
        m = table_of_offsets.Model(csv)
        runs = m.loft_line_n_runs(0)
        self.assertEqual(
            [[(0, 1), (12, 2)], [(48, 5), (60, 6)]],
            [[(round(x), round(y)) for x, y in r] for r in runs],
        )
        self.assertEqual([], m.loft_line_n_runs(1))


class Test_StraightLine(unittest.TestCase):
    def table(self, text, grid=None, unit=None):
        d = tempfile.mkdtemp()
        csv = os.path.join(d, "t.csv")
        with open(csv, "w") as f:
            f.write(text)
        if grid is not None:
            with open(os.path.join(d, "t.grid"), "w") as f:
                f.write(grid)
        if unit is None and (grid is None or "unit" not in grid):
            unit = "ftin"
        return table_of_offsets.Model(csv, unit=unit)

    def test_length_to_offset(self):
        f = table_of_offsets.length_to_offset
        self.assertEqual("0-3-4", f(3.5, "ftin"))
        self.assertEqual("1-2-3+", f(12 + 2 + 3 / 8 + 1 / 16, "ftin"))
        self.assertEqual("0-0-0", f(0, "ftin"))
        # the round trip within 1/32"
        for v in (0.0, 0.01, 3.49, 17.77, 100.123):
            back = table_of_offsets.TableOfOffsets.offset2double(f(v, "ftin"))
            self.assertAlmostEqual(v, back, delta=1 / 32 + 1e-9)
        self.assertAlmostEqual(1.0, float(f(1.0, "mm")))  # not converted
        self.assertEqual("-0-7-3", f(-7.375, "ftin"))
        self.assertEqual("0-0-0", f(-0.01, "ftin"))
        for v in (-0.5, -7.375, -47.9, -100.123):
            back = table_of_offsets.TableOfOffsets.offset2double(f(v, "ftin"))
            self.assertAlmostEqual(v, back, delta=1 / 32 + 1e-9)

    def test_ftin_by_station_positions(self):
        """the cells are interpolated by x, not by the column number"""
        m = self.table(
            "#,A,B,C,D\nRow,1-0-0,straight,straight,2-0-0\n",
            "[stations.positions]\nA = 0\nB = 1\nC = 3\nD = 4\n",
        )
        self.assertEqual(["1-0-0", "1-3-0", "1-9-0", "2-0-0"], list(m._too.iloc[0, 1:]))
        # the offsets come out as inches
        self.assertAlmostEqual(15.0, m.offset_to_length(m._too.loc[0, "B"]))

    def test_mm_and_two_runs(self):
        m = self.table(
            "#,A,B,C,D,E\nRow,10,straight,30,straight,50\n" "Other,1,2,3,4,5\n",
            "[table]\nunit = 'mm'\n[stations]\nspacing = 1\n",
        )
        self.assertEqual(
            [10.0, 20.0, 30.0, 40.0, 50.0], [float(c) for c in m._too.iloc[0, 1:]]
        )
        self.assertEqual("2", m._too.loc[1, "B"])

    def test_constant_run(self):
        m = self.table("#,A,B,C\nRow,0-3-4,straight,0-3-4\n")
        self.assertEqual("0-3-4", m._too.loc[0, "B"])

    def test_needs_values_on_both_sides(self):
        for text in (
            "#,A,B,C\nRow,straight,1-0-0,2-0-0\n",
            "#,A,B,C\nRow,1-0-0,2-0-0,straight\n",
            "#,A,B,C\nRow,1-0-0,,straight\n",
            "#,A,B,C\nRow,straight,straight,straight\n",
        ):
            with self.assertRaises(ValueError, msg=text):
                self.table(text)

    def test_no_marker_no_change(self):
        m = self.table("#,A,B\nRow,1-0-0,\n")
        self.assertEqual("1-0-0", m._too.loc[0, "A"])
