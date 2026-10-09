# ORDER: what to upload to JLCPCB, rev A

Two separate orders, one per board; they can share a cart. Each folder is complete, and
its `UPLOAD_CHECK.txt` (made by `mfg/upload_check.py` from the folder itself) says READY TO
UPLOAD.

| | folder | boards | assembled | about (before shipping and duty) |
|---|---|---|---|---|
| HOLYBRO 10 TO CUBE 8 | `mfg/release/GPS_10to8/` | 5 | 5 | $24 |
| GPS ANY-TO-ANY | `mfg/release/GPS_AnyToAny/` | 5 | 2 | $34 |

For each board:

1. **Upload `<board>_gerbers.zip`.** JLCPCB reads 2 layers and the size: 28.0 x 39.2 mm, or
   44.0 x 93.0 mm.
2. **PCB options:** FR-4, 2 layers, qty 5, single PCB, 1.6 mm, green, white silkscreen,
   LeadFree HASL, 1 oz, vias tented, "Mark on PCB": **Remove Mark**. Leave everything else at
   its default.
3. **PCB Assembly:** on; Economic; top side; PCBA qty 5 (10-to-8) or 2 (any-to-any);
   **Confirm Parts Placement: yes**.
4. **Upload `<board>_bom.csv` and `<board>_cpl_jlcpcb_upload.csv`.** Not the `_kicad_native`
   CPL. Every line should match its LCSC code. Nothing is hand-soldered and nothing is on the
   back.
5. **In the placement preview, look at the parts `PLACEMENT_CHECKS.txt` lists.** Their
   rotations are predicted from JLCPCB's own drawings and have not been seen in a preview yet:
   - **GH headers (J1-J6):** the mouth at the board edge, pins inboard. JLCPCB's pin-1 dot is
     at the top end of a left-edge header and the bottom end of a right-edge one; the
     silkscreen says "pin 1" beside it.
   - **D1 (B5819W):** its cathode band toward the trace that goes up to J1's pin 8. That is to
     the left on the 10-to-8 board, and down on the any-to-any.
   - **J7 (any-to-any, 2x10 header):** a block over its 20 holes, JLCPCB's square pin 1 on the
     square pad at the bottom left.
   - **Already confirmed on GPiBridge:** U1 (XC6206) and the LEDs.
6. If anything in the preview looks wrong, do not turn it in their viewer. Note what you see
   and tell me: the fix goes into `mfg/jlc_rotation.py` and the CPL is made again (the
   CLAUDE_PCB.md rule).

After ordering, tag the release, and start `REVB_CHANGES.md` for anything found later.
For example:

    git tag -a revA -m "rev A, ordered" && git push -u origin main --tags

When the boards arrive: `HANDBOOK.md`.
