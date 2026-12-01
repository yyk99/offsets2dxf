## Create a DXF file from a boat table of offsets

Reads the table of offsets of a lines plan (a CSV file, e.g. in
feet-inches-eighths or in millimetres), lofts the lines of the profile, the
plan and the body plan, and writes them as DXF drawings (`ezdxf`). The grid of
the drawing (stations, waterlines, buttocks, diagonals, ...) is described in a
small meta data file next to the CSV.

## REQUIRED packages

    See requirements.txt

## BUILD and TESTING

### Linux

    git clone .../offsets2dxf
    cd offsets2dxf
    python3 -m venv ~/.venvs/off2dxf
    source ~/.venvs/off2dxf/bin/activate
    pip3 install -r requirements.txt

### Windows

In Visual Studio Code

    - Command Palette (Ctrl+Shift+P) 
        -> environment -> venv -> select python -> [x] requirements

### Tests and formatting

    python3 -m unittest discover -v -s ./tests -p "test_*.py"
    black .

## REFERENCES

    1. https://docs.python-guide.org/writing/structure/#test-suite

## USAGE

Run a project script; it writes its `.dxf` files into `./out` in the current
directory (git-ignored, created if needed). Use `--out-dir DIR` to write
somewhere else (a relative `DIR` is relative to the current directory):

    cd tutorial
    python3 project89.py            # -> out/tutorial_project89*.dxf
    python3 project89.py --out-dir /tmp/dxf

The scripts that use the public sample data are `project89.py`,
`project_tabby_cat.py`, `project_tabby_cat_meta.py` (the same model with the
grid read from a meta data file) and `project_ferrocement.py`; see
`sample_data/README.txt`. The other scripts (`projectbluemoon.py`,
`project181.py`, ...) read tables of the `sample_data_too` git submodule,
which is a private repository (`git submodule update --init` works only with
access to it); the tests that need it are skipped when it is missing.

### Units

The unit of the table is never guessed: pass `Model(csv, unit="mm")` or set
`unit` in `[table]` of the meta data file (if both are given they must
agree), otherwise `Model` raises ValueError. Units: `"ftin"`
(feet-inches-eighths, a notation rather than a unit), `"inch"`, `"ft"`,
`"mm"`, `"cm"`, `"m"`.

The model works in the unit of the table, nothing is converted: lengths of the
meta data file and the values returned by the model are in that unit. The
exception is `"ftin"`: its cells are converted to inches, so such a model works
in inches (`Model.units()`). The sizes of the drawing furniture (margins, text
heights) are given in inches and converted to the unit of the model.

The coordinates in the `.dxf` files are in the unit of the model by default
(inches for `ftin`); `--output-units inch|ft|mm|cm|m` (or
`Model.set_output_unit`) chooses another one. The unit is also stored in the
file (`$INSUNITS`).

## TABLE OF OFFSETS FORMAT

A CSV file. The first column (header `#`) holds line names (`Sheer`, `B 3'`,
`LWL` ...), the other columns are stations. Cells hold offsets as
`feet-inches-eighths` for `ftin`; an empty cell means "no point":

    #,33,32,30
    Sheer,,1-10-2,1-8-6
    B 3',,,1-8-6

- `1-10-2` = 1 ft 10 in 2/8 in = 22.25 in; `0-1` = 1 in; `1` = 12 in
- a trailing `+` / `-` adds / subtracts 1/16 in: `0-0-1+` = 0.1875 in
- the cell `straight` (`STRAIGHT LINE` in the books) is replaced when the
  table is loaded by the value on the straight line between the nearest
  values of its row
- a cell with two values (`0-2-0 and 0-3-0`) is an error unless
  `multi_value = "first"` is set in `[table]` (the first value is used)
- a table in another unit is plain numbers (e.g. millimetres, an empty cell
  for a dash), read with `Model(csv, unit="mm")`; see
  `tutorial/project_ferrocement.py` (`sample_data/a_ferrocement_hull/`)

The CSV is kept as it is in the source; a misprint is corrected by `[patches]`
of the meta data file, not in the CSV.

## META DATA FILE (the grid)

`Model(csv)` loads a TOML file next to the CSV with the same name and the
extension `.meta` (or `.grid`, a synonym); `meta=PATH` gives another file,
`meta=False` none. Unknown sections or keys are an error. Lengths are in the
unit of the table. Heights are above the base line (the datum) unless the file
says otherwise. Examples: `sample_data/offset_table.meta` (project 89) and
`sample_data/tabby_cat/offset_table.meta`.

| Section | What it holds |
|---|---|
| `[table]` | `unit`, `bow_station`, `multi_value`, `dwl` (the height of the design waterline) |
| `[stations]` | the position of a station comes from its place in the CSV columns: `origin` + n * `spacing` (the default spacing, 12, exists only for `ftin`); `positions = {FP = 3000}` gives x by name for stations that are not equally spaced |
| `[waterlines]` | `name = { height }` or `name = { dy }` (above `dwl`); `row` is the table row with the half-breadths (default: the name) |
| `[buttocks]` | `name = half-breadth` |
| `[diagonals]` | `name = { row, from = [0, y0], through = [x1, y1] }`: the line from `(0, y0)` through `(x1, y1)`; the table cell is the distance along it to the hull |
| `[keel]`, `[rabbet]`, `[chine]` | the table rows with the heights and half-breadths (`height_row`, `breadth_row`); for the keel and the rabbet also `siding` and `extra_points` (geometry that is not in the table) |
| `[body_plan]` | `station`, `dx`: the body plan centerline is `dx` right of the station for `placement="max_breadth"` (default: the widest station) |
| `[transom]` | a raked transom: `station` (its column) and the two `extra_points` that define the transom line in the profile view |
| `[ghost_line]`, `[sheet]` | the second values of a row; the layout of the drawing (`y_origins`, `vertical_borders`) |
| `[patches]` | corrections of cells: `"Row" = [{ station, value, was, note }]`; `was` must be the cell of the CSV, so a patch of a changed table fails |

A height written as `dy` is measured from `dwl`, so the height of the design
waterline is one number of the file:

    [table]
    unit = "ftin"
    dwl = 40.0                # inches above the base line

    [waterlines]
    "WL 1" = { dy = 9.0 }     # 49.0
    DWL    = { dy = 0.0 }     # 40.0
    "WL 2" = { dy = -9.0 }    # 31.0

    [diagonals]               # a point is [x, y] (absolute) or { x, dy }
    D1 = { row = "D. LOWER", from = { dy = 0.0 }, through = { x = 18.0, dy = -18.0 } }

The points of `extra_points` (`[rabbet]`, `[keel]`, `[transom]`) are
`{ station, dx, dy, height | height_row }`: `dx` to the right of the station
(default 0), the height above the datum or that of a table row (a waterline
name means the height of the waterline), and `dy` added to the height.
`[rabbet]` and `[keel]` points may also have `breadth` and `edge`. The two
points of `[transom]` put the points of its column on the transom line
(`Model.transom_line()`) at their height; `Model.plot_transom_line` joins them
in the profile and the plan view.

## ADDING A NEW BOAT

1. Put the CSV next to the others (`sample_data/<boat>/`).
2. Write the meta data file next to it (`offset_table.meta`): the unit, the
   stations, the waterlines, the buttocks, the diagonals if the plan gives
   them, the keel, the rabbet and the layout of the sheet.
3. Copy a script from `tutorial/` and subclass `table_of_offsets.Model`.
   The subclass overrides only what the file cannot say (see the `Model`
   docstring): `base_offset`, `body_points`, `set_under_waterline`, ... A
   method such as `station_positions` or `waterlines_positions` can still be
   overridden, and then wins over the file.
4. Loft lines with `loft_line_n(row)` (plan/profile lines) or
   `loft_body_line(station, [(breadth, height), ...])` (body plan lines);
   draw them with the `DXF` context manager. `Model.plot_keel_and_rabbet`
   draws the keel and the rabbet of the file.
   `tutorial/project89.py` and `tutorial/project_tabby_cat_meta.py` are
   examples with a meta data file.

## BODY PLAN OPTIONS

`Model.loft_body_lines(body_points, placement, sides)` (see
`tutorial/project89.py`):

- `placement="max_breadth"` (default) - the body plan centerline is on the
  station with the greatest breadth, in the middle of the profile view; a
  station of your choice: `station = "18"`, `dx = 12.0` in `[body_plan]` of the
  meta data file (`dx` to the right of the station, in the unit of the model:
  a point between two stations), `Model.set_body_plan_station("18", 12.0)` or
  the `centerline_station`, `centerline_dx` arguments (`"split"` turns from aft to forward at that station too);
  `"right"` - to the right of the profile view, clear of it;
  `"raw"` - no shift.
- `sides` - `"half"`: the half-breadth only; `"both"`: both halves of
  every station; `"split"`: the usual body plan, aft stations to the left and
  forward stations to the right of the centerline. The bow end is given by
  `Model.set_bow_station("<station>")` (or the `bow_station` argument, or
  `bow_station` of `[table]`); if it is not set, the bow is the end with the
  greater x.
  The default is `"split"` for a body plan in the middle of the profile view
  (`placement="max_breadth"`) and `"half"` otherwise (`Model.body_plan_sides`);
  pass `sides` to choose another one.

With `placement="right"` the base line and the waterlines of the profile view
are extended through the body plan and named where the profile view ends; its
vertical centerline and its buttock lines (`buttocks_positions`, to the right
of the centerline for `sides="half"`, on both sides otherwise) are drawn
(`Model.body_plan_grid_options`, `Model.plot_grid`).

The waterlines are always part of the body lines when the table has them:
`loft_body_lines` adds a point for every waterline of `waterlines_positions()`
whose half-breadth row is in the table (the row name is the waterline name, or
`row` of `[waterlines]`; override `Model.waterline_row(name)` if it differs).
The height is the position of the waterline.

The diagonals of a body plan are given by `[diagonals]` of the meta data file
(or the overridable `Model.diagonals_positions()`: `{name: (y0, x1, y1)}` in
the unit of the model, heights above the base line). A diagonal is the
straight line from the point `(0, y0)` on the centerline through the point
`(x1, y1)`; the table cell of a station is the distance along that line from
`(0, y0)` to the hull (the row name is the diagonal name, or
`Model.diagonal_row(name)`). Like the waterlines, the hull points of the
diagonals that have a row in the table are added to every body line
(`Model.diagonal_body_points`, `DiagonalPoint`), and the diagonals are drawn as
grid lines, named at the second point (`Model.diagonal_segments`). In the plan
view the half-breadths of the diagonal points are drawn below the centre line,
opposite to the waterlines (`Model.loft_diagonal_plan_lines`,
`Model.plot_diagonal_plan_lines`). The default is no diagonals.
`Model.check_diagonals` compares every diagonal cell with the hull made of the
other rows of the station and reports the suspect cells
(`Model.diagonal_check_report`).

The first of the `body_points` is the sheer. `loft_body_lines` joins the
sheer points of the consecutive stations into the sheer line, one polyline per
side of the centerline. A station whose table cell for the sheer is empty is
skipped (the line is not extrapolated). `loft_body_lines` returns a
`BodyLines`, a `dict` `{station: [polyline, ...]}` with the attribute `sheer`
(`Model.body_sheer_polylines(lines)`).

The rabbet line and the keel line are made the same way from the points
returned by `Model.rabbet_body_point()` and `Model.keel_body_point()` (a
`(breadth, height)` item as in `body_points`; `None` means no such line). The
base class takes them from `[rabbet]` and `[keel]` of the meta data file when
there are rows there; a subclass can override them. `BodyLines.rabbet`,
`BodyLines.keel`, `Model.body_rabbet_polylines(lines)`,
`Model.body_keel_polylines(lines)`. The keel line (the keel points of the
stations) is not the keel link below.

The lowest point of every body line (the keel) is joined to the centerline by
a horizontal segment; pass `keel_link=False` to omit it.

`Model.plot_body_lines(dxf, lines)` draws the body lines and writes the
station name above the top end of every body line (`labels=False` to omit)
and the sheer, rabbet and keel lines (`sheer=False`, `rabbet=False`,
`keel=False` to omit).
`Model.plot_body_plan_grid(dxf, lines)` draws the grid of a body plan alone:
the base line, the waterlines, the centerline `CL`, the buttock lines and the
diagonals.

The lofted lines are in the DXF layers `red_profile_view`, `red_plan_view`
and `red_body_view` (`DXF.add_red_polyline(poly, view=...)`, or a
`with dxf.view("plan"):` block); `project89.py` and `projectbluemoon.py` use
them, the other scripts draw into the layer `red`.

Each tutorial script writes the full drawing, a variant with the body plan to
the right, a split one and a body-lines-only file (with the grid, the sheer,
rabbet and keel lines and the keel links).

## DOCUMENTATION OF THE CODE

Module, class and method docstrings in `table_of_offsets.py`.
