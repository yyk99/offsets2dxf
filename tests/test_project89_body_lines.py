"""Generate the body lines of project 89 (sample_data/offset_table.csv)"""

from context import table_of_offsets

import os
import sys
import tempfile
import unittest

import ezdxf

source_directory = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(source_directory, "tutorial"))


class Test_Project89BodyLines(unittest.TestCase):
    def setUp(self):
        from project89 import Project89

        self.project = Project89()
        # the meta file centres the body plan between the stations 18 and 16;
        # these tests are about the default: the widest station
        self.project.set_body_plan_station(None)

    def test_body_plan_between_the_stations_18_and_16(self):
        project = type(self.project)()
        self.assertEqual("18", project.body_plan_station())
        project.body_lines("max_breadth", "half")
        positions = project.station_positions()
        self.assertEqual(
            (positions["18"] + positions["16"]) / 2, project.body_plan_centerline_x
        )

    def test_body_lines_per_station(self):
        lines = self.project.body_lines("max_breadth", "half")
        self.assertEqual(18, len(lines))
        for station, polys in lines.items():
            (poly,) = polys
            heights = [y for _, y in poly]
            self.assertEqual(sorted(heights, reverse=True), heights, station)
        # 13 points, the D1-D3 points, the keel point (the "and" cell of the
        # Profile Plan, first value), the ghost point (its second value) and
        # the link from the keel to the centerline
        self.assertEqual(19, len(lines["18"][0]))
        self.assertEqual(self.project.body_plan_centerline_x, lines["18"][0][-1][0])

    def test_ghost_line(self):
        """the ghost line is in the plan view (the second values of the Profile
        Plan above the base line of the plan, like a waterline), in the profile
        view (a horizontal segment at -51" over the stations 20-16) and in the
        body lines (the second values of
        the Profile Plan: 3.0, 4.75 and 5.0 at the stations 20, 18 and 16)"""
        self.assertEqual(
            [(156, 123.0), (180, 124.75), (204, 125.0)],
            self.project.loft_ghost_plan_line(),
        )
        self.assertEqual(
            [(156, -51.0), (204, -51.0)], self.project.loft_ghost_profile_line()
        )
        lines = self.project.body_lines("raw", "half")
        cl = self.project.body_plan_centerline_x
        for station, breadth in (("20", 3.0), ("18", 4.75), ("16", 5.0)):
            self.assertIn((cl + breadth, -51.0), lines[station][0], station)
        for station in ("14", "22"):  # no second value
            # (the keel of the station 14 is at -51 too, on the centerline)
            self.assertEqual(
                [], [x for x, y in lines[station][0] if y == -51.0 and x > cl], station
            )
        sources = self.project.loft_body_line_sources(
            "18", self.project.body_points()
        )
        self.assertIn((4.75, -51.0, "Profile Plan (2nd)", -51.0), sources)

    def test_default_sides(self):
        model = table_of_offsets.Model
        # in the middle of the profile view: split; otherwise: half
        self.assertEqual("split", model.body_plan_sides("max_breadth"))
        self.assertEqual("half", model.body_plan_sides("right"))
        self.assertEqual("half", model.body_plan_sides("raw"))
        self.assertEqual("both", model.body_plan_sides("max_breadth", "both"))

        default = self.project.body_lines()
        self.assertEqual(default, self.project.body_lines("max_breadth", "split"))
        # the midship station is drawn on both sides, the others on one
        counts = sorted(len(p) for p in default.values())
        self.assertEqual([1] * 17 + [2], counts)
        self.assertEqual(
            self.project.body_lines("right", "half"), self.project.body_lines("right")
        )
        self.assertEqual(
            self.project.body_lines("raw", "half"), self.project.body_lines("raw")
        )

    def test_station_18_points(self):
        (poly,) = self.project.body_lines("raw")["18"]
        # the sheer is the top point: 1/2w Deck 4-3-0 at height Sheer 1-7-6
        self.assertEqual((51.0, 19.75), poly[0])
        # the LWL point: breadth 3-9-6, height 0
        self.assertIn((45.75, 0.0), poly)

    def test_placement(self):
        raw = self.project.body_lines("raw")
        widest = max(raw, key=lambda s: max(x for x, _ in raw[s][0]))
        positions = self.project.station_positions()

        mid = self.project.body_lines("max_breadth", "half")
        self.assertEqual(raw[widest][0][0][0] + positions[widest], mid[widest][0][0][0])
        self.assertEqual(raw["18"][0][0][1], mid["18"][0][0][1])  # y is not changed

        right = self.project.body_lines("right")
        left_edge = min(
            x for p in table_of_offsets.Model.body_polylines(right) for x, _ in p
        )
        self.assertGreater(left_edge, max(positions.values()))

        with self.assertRaises(ValueError):
            self.project.body_lines("nowhere")

    def test_sides(self):
        positions = self.project.station_positions()
        raw = self.project.body_lines("raw")
        widest = max(raw, key=lambda s: max(x for x, _ in raw[s][0]))

        both = self.project.body_lines("raw", "both")
        (poly,) = both["18"]
        (half,) = raw["18"]
        # the keel point on the centerline is shared by the two halves
        self.assertEqual(2 * len(half) - 1, len(poly))
        self.assertEqual(half[0], poly[0])
        self.assertEqual((-half[0][0], half[0][1]), poly[-1])

        split = self.project.body_lines("raw", "split")
        for station, polys in split.items():
            xs = positions[station]
            sides = [p[0][0] > 0 for p in polys if p]
            if station == widest:
                self.assertEqual([False, True], sides)
            elif xs < positions[widest]:
                self.assertEqual([False], sides, station)  # aft: left
            else:
                self.assertEqual([True], sides, station)  # forward: right

        with self.assertRaises(ValueError):
            self.project.body_lines("raw", "nowhere")

    def test_bow_station(self):
        positions = self.project.station_positions()
        self.assertEqual("0", self.project.bow_station())
        default = self.project.body_lines("raw", "split")

        # the bow at the other end: forward and aft swap
        self.project.set_bow_station("33")
        swapped = self.project.body_lines("raw", "split")
        for station in ("30", "6"):
            # a station aft of the midship is on the left, forward on the right
            self.assertEqual(1, len(default[station]))
            self.assertEqual(1, len(swapped[station]))
            self.assertNotEqual(
                default[station][0][0][0] > 0, swapped[station][0][0][0] > 0, station
            )
        # the argument overrides the setting
        back = self.project.body_lines("raw", "split", bow_station="0")
        self.assertEqual(default, back)

        with self.assertRaises(KeyError):
            self.project.set_bow_station("99")
        raw = self.project.body_lines("raw")
        widest = max(raw, key=lambda s: max(x for x, _ in raw[s][0]))
        with self.assertRaises(ValueError):
            self.project.body_lines("raw", "split", bow_station=widest)

    def test_right_placement_keeps_left_half_clear(self):
        lines = self.project.body_lines("right", "split")
        xs = [x for p in self.project.body_polylines(lines) for x, _ in p]
        self.assertGreater(min(xs), max(self.project.station_positions().values()))

    def test_grid_for_right_placement(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89_right.dxf")
            self.project.save_model_as(out, body_placement="right")
            doc = ezdxf.readfile(out)
            grid = [
                [tuple(p)[:2] for p in e.points()]
                for e in doc.modelspace()
                if e.dxf.layer == "grid" and e.dxftype() == "POLYLINE"
            ]
            lines = self.project.body_lines("right")
            body_x = max(x for p in self.project.body_polylines(lines) for x, _ in p)
            cl_x = self.project.body_plan_centerline_x

            # the base line (y == 0) and the waterlines run through the body plan
            for y in (0, 12.0, -12.0):
                reach = max(x for g in grid for x, gy in g if gy == y)
                self.assertGreater(reach, body_x, y)
            # a vertical centerline of the body plan
            vertical = [g for g in grid if len(g) == 2 and g[0][0] == g[1][0] == cl_x]
            self.assertEqual(1, len(vertical))

    def test_buttocks_in_body_plan(self):
        def vertical_grid_x(**kwargs):
            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "p89.dxf")
                self.project.save_model_as(out, **kwargs)
                doc = ezdxf.readfile(out)
                xs = set()
                for e in doc.modelspace():
                    if e.dxf.layer == "grid" and e.dxftype() == "POLYLINE":
                        pts = [tuple(p)[:2] for p in e.points()]
                        if len(pts) == 2 and pts[0][0] == pts[1][0]:
                            xs.add(pts[0][0])
                # leave out the station lines
                return xs - set(self.project.station_positions().values())

        project = self.project
        right = vertical_grid_x(body_placement="right")
        cl = project.body_plan_centerline_x
        for offset in project.buttocks_positions().values():
            self.assertIn(cl + offset, right)
            self.assertNotIn(cl - offset, right)

        both = vertical_grid_x(body_placement="right", body_sides="split")
        cl = project.body_plan_centerline_x
        for offset in project.buttocks_positions().values():
            self.assertIn(cl + offset, both)
            self.assertIn(cl - offset, both)

        # nothing is added for the default placement
        default = vertical_grid_x()
        self.assertEqual(set(), default)

    def test_no_centerline_for_default_placement(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89.dxf")
            self.project.save_model_as(out)
            doc = ezdxf.readfile(out)
            texts = [e.dxf.text for e in doc.modelspace() if e.dxftype() == "TEXT"]
            self.assertNotIn("CL", texts)

    def test_centerline_at_the_chosen_location(self):
        """the body plan centerline is drawn at [body_plan]: between the
        stations 18 and 16"""
        project = type(self.project)()
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89.dxf")
            project.save_model_as(out)
            msp = ezdxf.readfile(out).modelspace()
        x = project.body_plan_centerline_x
        positions = project.station_positions()
        self.assertEqual((positions["18"] + positions["16"]) / 2, x)
        texts = [e for e in msp if e.dxftype() == "TEXT" and e.dxf.text == "CL"]
        self.assertEqual(1, len(texts))
        verticals = [
            e
            for e in msp.query("POLYLINE")
            if {p[0] for p in e.points()} == {x}
        ]
        self.assertEqual(1, len(verticals))

    def test_waterline_plan_labels(self):
        """the waterlines drawn in the plan view are named at their end"""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89.dxf")
            self.project.save_model_as(out)
            doc = ezdxf.readfile(out)
        plan_y = self.project.plan_centerline_y()
        texts = {
            (t.dxf.text, round(t.dxf.insert.x, 6), round(t.dxf.insert.y, 6))
            for t in doc.modelspace().query("TEXT")
            if t.dxf.insert.y < plan_y + 20
        }
        drawn = [
            "WL + 2'",
            "WL + 1'",
            'WL + 6"',
            "LWL",
            'WL - 6"',
            "WL - 1'",
            "WL - 2'",
            "WL - 3'",
            "WL - 4'",
        ]
        for name in drawn:
            x, y = self.project.loft_line_n_sorted(
                self.project.line_to_index(name)
            )[-1]
            self.assertIn(
                (name, round(x + self.project.inches(1), 6), round(y, 6)), texts, name
            )

    def test_profile_at_station_14_is_the_second_value(self):
        """the cell of the Profile at the station 14 has two values, the
        second one is the keel profile ([patches] of the meta file)"""
        x = self.project.station_positions()["14"]
        offset = table_of_offsets.TableOfOffsets.offset2double
        keel = dict(self.project.loft_line_n(5))
        self.assertEqual(-offset("4-8-4"), keel[x])
        self.assertEqual(
            "4-3-0 and 4-8-4", self.project.patches()[0].was
        )

    def test_plan_view_has_the_rabbet_and_keel_lines(self):
        """the Rabbet Plan and Profile Plan rows are drawn in the plan view"""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89.dxf")
            self.project.save_model_as(out)
            doc = ezdxf.readfile(out)
        drawn = [
            [(round(x, 6), round(y, 6)) for x, y, *_ in e.points()]
            for e in doc.modelspace().query("POLYLINE")
        ]
        for row in ("Rabbet Plan", "Profile Plan"):
            line = self.project.loft_line_n(self.project.line_to_index(row))
            self.assertIn([(round(x, 6), round(y, 6)) for x, y in line], drawn, row)

    def test_ghost_points_are_marked_in_the_body_lines(self):
        """the points of the ghost line (stations 20, 18 and 16) are marked
        and labelled in the body view"""
        # the centerline of the meta file is between the stations 18 and 16:
        # the stations 20 and 18 are aft (left), 16 is forward (right)
        project = type(self.project)()
        lines = project.body_lines("max_breadth", "split")
        cl = project.body_plan_centerline_x
        self.assertEqual(
            {
                "G20": (cl - 3.0, -51.0),
                "G18": (cl - 4.75, -51.0),
                "G16": (cl + 5.0, -51.0),
            },
            {l: (x, y) for x, y, l in lines.ghost_points},
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89_body.dxf")
            project.save_body_lines_as(out)
            msp = ezdxf.readfile(out).modelspace()
        texts = {e.dxf.text for e in msp.query("TEXT")}
        self.assertTrue({"G20", "G18", "G16"} <= texts)
        circles = {
            (round(e.dxf.center.x, 6), round(e.dxf.center.y, 6))
            for e in msp.query("CIRCLE")
        }
        self.assertIn((round(cl + 5.0, 6), -51.0), circles)

    def test_lines_are_in_the_layers_of_their_views(self):
        """the lofted lines are in red_profile_view, red_plan_view and
        red_body_view, none in the plain red layer"""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89.dxf")
            self.project.save_model_as(out)
            doc = ezdxf.readfile(out)
        msp = doc.modelspace()
        layers = {}
        for e in msp.query("POLYLINE"):
            layers.setdefault(e.dxf.layer, []).append(
                [(round(x, 6), round(y, 6)) for x, y, *_ in e.points()]
            )
        for layer in ("red_profile_view", "red_plan_view", "red_body_view"):
            self.assertIn(layer, doc.layers)
            self.assertTrue(layers.get(layer), layer)
        self.assertNotIn("red", layers)

        def line(row):
            return [
                (round(x, 6), round(y, 6))
                for x, y in self.project.loft_line_n(self.project.line_to_index(row))
            ]

        self.assertIn(line("Profile"), layers["red_profile_view"])
        self.assertIn(line("Rabbet"), layers["red_profile_view"])
        self.assertIn(line("LWL"), layers["red_plan_view"])
        self.assertIn(line("Rabbet Plan"), layers["red_plan_view"])
        # a body line of a station
        station_20 = [
            [(round(x, 6), round(y, 6)) for x, y in poly]
            for poly in self.project.body_lines()["20"]
        ]
        for poly in station_20:
            self.assertIn(poly, layers["red_body_view"])

    def test_profile_view_has_the_keel_line(self):
        """the Profile row (the keel) is drawn in the profile view"""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89.dxf")
            self.project.save_model_as(out)
            doc = ezdxf.readfile(out)
        keel = [tuple(p) for p in self.project.loft_line_n(5)]
        drawn = [
            [(round(x, 6), round(y, 6)) for x, y, *_ in e.points()]
            for e in doc.modelspace().query("POLYLINE")
        ]
        self.assertIn([(round(x, 6), round(y, 6)) for x, y in keel], drawn)

    def test_body_lines_file_has_grid(self):
        """the body lines file shows the grid: base line, CL, waterlines and
        buttocks"""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89_body.dxf")
            self.project.save_body_lines_as(out)
            msp = ezdxf.readfile(out).modelspace()
            grid = [e for e in msp if e.dxf.layer == "grid"]
            labels = [e.dxf.text for e in msp if e.dxftype() == "TEXT"]
            n_wl = len(self.project.waterlines_positions())
            n_b = len(self.project.buttocks_positions())
            n_d = len(self.project.diagonals_positions())
            # base line + waterlines + CL + buttocks and diagonals on both
            # sides (split)
            self.assertEqual(1 + n_wl + 1 + 2 * n_b + 2 * n_d, len(grid))
            self.assertIn("CL", labels)
            self.assertIn("baseline", labels)
            for name in self.project.waterlines_positions():
                self.assertIn(name, labels)

    def test_sheer_line(self):
        """the sheer points of the consecutive stations are joined, one line
        per side of the centerline"""
        lines = self.project.body_lines("raw", "split")
        left, right = None, None
        for poly in self.project.body_sheer_polylines(lines):
            if poly[0][0] < 0:
                left = poly
            else:
                right = poly
        self.assertIsNotNone(left)
        self.assertIsNotNone(right)
        # the points are the sheer points of the table, not the highest points
        first = ("1/2w Deck", "Sheer")
        expected = []
        for station, polys in lines.items():
            sp = self.project.loft_body_line(station, [first], skip_missing=True)
            for poly in polys:
                if sp:
                    expected.append(
                        (sp[0][0] if poly[0][0] > 0 else -sp[0][0], sp[0][1])
                    )
        self.assertEqual(sorted(expected), sorted(left + right))
        self.assertEqual(len(left), len(set(left)))
        # half: only one line, on the right
        half = self.project.body_lines("raw", "half")
        (only,) = self.project.body_sheer_polylines(half)
        # a station without the sheer cell is skipped
        n_sheer = len(
            [s for s in half if self.project.loft_body_line(s, [first], True)]
        )
        self.assertEqual(len(only), n_sheer)
        self.assertLess(n_sheer, len([s for s in half if half[s]]))
        # both: the sheer of the left half is the mirror of the right one
        both = self.project.body_lines("raw", "both")
        l, r = sorted(self.project.body_sheer_polylines(both), key=lambda p: p[0][0])
        self.assertEqual(sorted((-x, y) for x, y in l), sorted(r))

    def test_rabbet_line(self):
        """the rabbet points of the consecutive stations are joined, one line
        per side of the centerline"""
        lines = self.project.body_lines("raw", "split")
        rabbet = self.project.body_rabbet_polylines(lines)
        self.assertEqual(2, len(rabbet))
        point = self.project.rabbet_body_point()
        expected = []
        for station, polys in lines.items():
            rp = self.project.loft_body_line(station, [point], skip_missing=True)
            for poly in polys:
                if rp:
                    expected.append(
                        (rp[0][0] if poly[0][0] > 0 else -rp[0][0], rp[0][1])
                    )
        self.assertEqual(sorted(expected), sorted(rabbet[0] + rabbet[1]))

        # a model without the rabbet has no rabbet line
        class NoRabbet(type(self.project)):
            def rabbet_body_point(self):
                return None

        self.assertEqual([], NoRabbet().body_rabbet_polylines(NoRabbet().body_lines()))

    def test_keel_line(self):
        """the keel points of the consecutive stations are joined, one line
        per side of the centerline"""
        lines = self.project.body_lines("raw", "split")
        keel = self.project.body_keel_polylines(lines)
        self.assertEqual(2, len(keel))
        point = self.project.keel_body_point()
        expected = []
        for station, polys in lines.items():
            kp = self.project.loft_body_line(station, [point], skip_missing=True)
            for poly in polys:
                if kp:
                    expected.append(
                        (kp[0][0] if poly[0][0] > 0 else -kp[0][0], kp[0][1])
                    )
        self.assertEqual(sorted(expected), sorted(keel[0] + keel[1]))

    def test_station_labels(self):
        """every body line has its station name above its top end"""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "p89_body.dxf")
            self.project.save_body_lines_as(out)
            doc = ezdxf.readfile(out)
            red = [e for e in doc.modelspace() if e.dxf.layer.startswith("red")]
            lines = self.project.body_lines()
            # the grid labels (CL, waterlines, buttocks) are texts as well
            texts = [
                e
                for e in doc.modelspace()
                if e.dxftype() == "TEXT" and e.dxf.text in lines
            ]
            # a label per body line; the sheer lines have none
            lines = self.project.body_lines()
            n_extra = (
                len(self.project.body_sheer_polylines(lines))
                + len(self.project.body_rabbet_polylines(lines))
                + len(self.project.body_keel_polylines(lines))
            )
            self.assertEqual(len(red) - n_extra, len(texts))

            expected = sorted(
                (
                    station,
                    round(max(p, key=lambda pt: pt[1])[0], 3),
                    round(max(p, key=lambda pt: pt[1])[1] + 1, 3),
                )
                for station, polys in lines.items()
                for p in polys
            )
            actual = sorted(
                (
                    e.dxf.text,
                    round(e.dxf.align_point.x, 3),
                    round(e.dxf.align_point.y, 3),
                )
                for e in texts
            )
            self.assertEqual(expected, actual)

    def test_generate_dxf(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "project89_body.dxf")
            self.project.save_body_lines_as(out)  # the default: split
            doc = ezdxf.readfile(out)
            red = [e for e in doc.modelspace() if e.dxf.layer.startswith("red")]
            # one polyline per station, two for the midship station, and the
            # sheer, rabbet and keel lines of each side
            self.assertEqual(19 + 2 + 2 + 2, len(red))


if __name__ == "__main__":
    unittest.main()
