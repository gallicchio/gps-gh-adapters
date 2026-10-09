# hardware/lib: everything the boards are drawn with

Made by `gen/library.py`; do not edit by hand.  Both boards' projects
(`hardware/GPS_10to8/`, `hardware/GPS_AnyToAny/`) read it through their
`sym-lib-table` and `fp-lib-table`, by a path relative to the project.

- `GPSAdapters.kicad_sym`: KiCad's own symbols (flattened, so nothing points at a
  library you may not have), the three GPS connectors drawn from `gen/pinout.py`
  (every pin named for its signal), and the power flags.
- `GPSAdapters.pretty/`: KiCad's own footprints.  The 8 and 6-pin GH headers'
  mounting pads are 0.30 mm longer toward the mating face than KiCad's, so that
  JUSHUO's GH125 (whose pads sit 0.30 mm further forward than JST's) solders as
  well as JST's own SM08B/SM06B.
- `GPSAdapters.3dshapes/`: KiCad's STEP models.

Licences: KiCad's symbols, footprints and 3D models are CC-BY-SA 4.0 with the
KiCad libraries' exception (using them in a design does not put the design
under CC-BY-SA).  The rest is this project's (see `LICENSE`).
