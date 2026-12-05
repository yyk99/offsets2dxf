"""Pinky: model for sample_data_too/offset_table_pinky.csv.

The table is in feet-inches-eighths. Half-breadths (rows "Deck at Side",
"WL3A" ... "WL2B", "Rabbet", "Keel") come first, then the heights (rows
"Sheer", "Butt I" ... "Butt III", "Profile", "Rabbet Height"), then the
diagonals ("Diagonal A" ... "Diagonal D"). The heights are measured from the
DWL (negative below it, written ``-0-7-3``), so their base is ``dwl`` of the
meta data file. The grid (stations, waterlines, buttocks, diagonals, rabbet,
keel) is read from sample_data_too/offset_table_pinky.meta, which still has
TODO placeholders: it must give ``dwl`` in [table] and the positions of the
columns "Stn.Post" and "Stem" before this script can run.

Run: ``python3 project_pinky.py [--out-dir DIR] [--output-units UNIT]`` writes,
into ./out (in the current directory) or DIR, tutorial_project_pinky.dxf
(the profile and plan views with the body lines) and
tutorial_project_pinky_body.dxf (the body lines only) and
tutorial_project_pinky_station7_5.dxf, ..._station1.dxf (the body lines of
the stations 7 1/2 and 1 with every point labelled).
"""

import context
from context import table_of_offsets

import os


#
# Model implementation specific for the sample data
#
class ProjectPinky(table_of_offsets.Model):
    # the rows of the table the profile and plan views draw, by name
    # (the rabbet and the keel are drawn by plot_keel_and_rabbet)
    PROFILE_ROWS = ["Sheer", "Butt I", "Butt II", "Butt III"]
    PLAN_ROWS = ["Deck at Side", "WL3A", "WL2A", "WL1A", "DWL", "WL1B", "WL2B"]
    # the rows of heights above/below the DWL
    HEIGHT_ROWS = PROFILE_ROWS + ["Profile", "Rabbet Height"]

    def __init__(self, csv: str = None):
        super().__init__(
            csv
            or os.path.join(
                os.path.dirname(__file__), "../sample_data_too/offset_table_pinky.csv"
            ),
            unit="ftin",
        )

    def base_offset(self, line_name: str):
        """(virtual) Returns the vertical offset for the given line"""
        if line_name in self.HEIGHT_ROWS:
            return self.dwl()

        # the line_name is one of 'plane' lines
        if line_name in self.PLAN_ROWS + ["Rabbet", "Keel"]:
            return self.plan_centerline_y()

        return 0

    def plot_rows(self, dxf, rows, view=None):
        """Draw the lines of the table rows named in ``rows`` into the layer
        of the ``view`` ("profile" or "plan")"""
        for name in rows:
            dxf.add_red_polyline(self.loft_line_n(self.line_to_index(name)), view=view)

    def diagonal_extension(self):
        """The meta file gives the direction of a diagonal, not its length:
        the diagonals reach 6" beyond the farthest hull point"""
        return 6.0

    def rabbet_body_point(self):
        return ("Rabbet", "Rabbet Height")

    def keel_body_point(self):
        return ("Keel", "Profile")

    def body_points(self):
        """The (breadth, height) points of a body line, without the waterlines
        (``loft_body_lines`` adds them). A string is a table row, a number is
        inches."""
        return [
            ("Deck at Side", "Sheer"),
            ("Rabbet", "Rabbet Height"),
            ("Keel", "Profile"),
            # buttocks: height from the table, breadth is the buttock
            (36.0, "Butt III"),
            (24.0, "Butt II"),
            (12.0, "Butt I"),
        ]

    def body_lines(
        self,
        placement: str = "max_breadth",
        sides: str = None,
        bow_station: str = None,
    ):
        """Return {station: polyline} with the body plan line of every station"""
        return self.loft_body_lines(
            self.body_points(), placement, sides=sides, bow_station=bow_station
        )

    def save_station_as(self, filename_dxf: str, station: str):
        """Save the body line of one station for checking the data: every point
        is labelled with the table rows its coordinates come from."""
        with self.open_dxf(filename_dxf) as dxf:
            self.plot_annotated_body_line(
                dxf, station, self.body_points(), point_text_height=1.0
            )

    def save_body_lines_as(
        self, filename_dxf: str, placement: str = "max_breadth", sides: str = None
    ):
        """Save the body lines and their grid (base line, centerline,
        waterlines, buttocks); no plan/profile lines"""
        with self.open_dxf(filename_dxf) as dxf:
            lines = self.body_lines(placement, sides)
            self.plot_body_plan_grid(dxf, lines)
            self.plot_body_lines(dxf, lines)

    def save_model_as(
        self,
        filename_dxf: str,
        body_placement: str = "max_breadth",
        body_sides: str = None,
    ):
        body_lines = self.body_lines(body_placement, body_sides)
        grid_options = {}
        if body_placement == "right":
            grid_options = self.body_plan_grid_options(body_lines, body_sides)

        with self.open_dxf(filename_dxf) as dxf:
            self.plot_grid(dxf, **grid_options)

            self.plot_rows(dxf, self.PROFILE_ROWS, "profile")
            self.plot_rows(dxf, self.PLAN_ROWS, "plan")
            self.plot_waterline_plan_labels(dxf)

            # the keel and the rabbet, in the profile and plan views, as the
            # grid file gives them ([keel], [rabbet])
            self.plot_keel_and_rabbet(dxf)

            # the ends of the sheer line of the plan view to the centerline
            self.plot_sheer_end_lines(dxf)

            # the diagonals in the plan view, below the plan centerline
            self.plot_diagonal_plan_lines(dxf)

            self.plot_body_lines(dxf, body_lines)


if __name__ == "__main__":
    args = table_of_offsets.parse_script_args(description=__doc__)
    out_dir = args.out_dir

    def out(name):
        return os.path.join(out_dir, name)

    proj = ProjectPinky()
    proj.set_output_unit(args.output_units)
    proj.save_model_as(out("tutorial_project_pinky.dxf"))
    print("Saved as:", out("tutorial_project_pinky.dxf"))
    proj.save_body_lines_as(out("tutorial_project_pinky_body.dxf"))
    print("Saved as:", out("tutorial_project_pinky_body.dxf"))
    if False:
        # DEBUG: stations, every point labelled with the source of its coordinates
        for station, suffix in (("7 1/2", "7_5"), ("1", "1")):
            name = out("tutorial_project_pinky_station%s.dxf" % suffix)
            proj.save_station_as(name, station)
            print("Saved as:", name)
    # the diagonal rows against the hull: the misprints of the table
    print(proj.diagonal_check_report(proj.check_diagonals(proj.body_points())))

# end of file
