# P1 edge rails added by JLC (20 Nov 2026)

JLC added two 5 mm process rails to P1, so the panel is 80.85 x 127.0 mm instead of our 70.85 x 127.0 mm. The rails run along the two 127 mm sides.

## Why JLC added them
JLC's assembly line grips the panel along two edges, and parts must stay about 5 mm clear of those edges. On the main board, 99 parts have their body within 5 mm of the main's -X edge. Without rails, the panel cannot go through SMT. Rails are therefore needed. Turning them off, or making them "Added by Customer" (a new cart item), is not recommended.

## Where they touch our boards
| Rail | Attaches to | What is near that edge | Risk |
|---|---|---|---|
| Left (-X) | main board -X edge, panel X 98.47 | no pad within 1.0 mm of the edge | low: the nubs must be filed flush like our own tabs |
| Right (+X) | the HALF board's +X edge, panel X 169.40, Y -206.8 to -180.2 (the main does not reach this side) | **Y28110 (SX1M 8.192 MHz oscillator, bottom side) pads 0.26 mm from the edge**, panel X 166.56 to 169.26, CPL Y -198.47 to -196.32; C28199 pad 0.54 mm from the edge | **real**: snapping a tab next to the oscillator can crack its joints or the ceramic package, and filing that edge flush risks the pads. JLC cannot V-cut this edge (its rule keeps copper at least 0.4 mm from a V-cut). |

The half's +X edge is also the edge that sits against the saddle's Y8110 lip, so leftover nubs there would also affect the fit.

## Ask JLC before production (message for the engineer)
> Order W2026112008511240, panel P1. The edge rails you added are fine. Please:
> 1. Join the rails with stamp holes (mouse bites), not V-cut.
> 2. The right-hand rail joins the small board. Its oscillator Y28110 (bottom side) has pads only 0.26 mm from that edge, at X 166.6 to 169.3 mm and Y -199.5 to -196.3 mm (our CPL coordinates). Please keep every rail tab at least 3 mm away from Y28110 and C28199, for example one tab near each end of that edge (Y about -203 and about -184).
> 2b. If that is not possible, please join the right-hand rail to the panel without touching the small board's edge near Y28110, or tell us the options.
> 3. Please send the panel drawing with the rails and tab positions before production.

## Depanelising (adds to assembly plan 2.4b)
Break off the two rails first, then our own tabs. Cut the rail tabs with flush cutters at the stamp holes, never by bending, and file the nubs flush. On the half's +X edge, file only at the tab nubs, away from Y28110. Gates: main width <= 43.85 + 0.05 mm at 3 places (as 2.4b); half +X edge has no nub standing proud before it goes into the saddle; Y28110 joints are inspected under the microscope after depanelising.

## MicroLab edge keep-out (checked 20 Nov ~13:37 PST)
Quest's card drawing (`W1D-header-quest/FINDINGS.md` F9): 2.00 mm keep-out on both long edges, both faces, and 4.00 mm at the connector end. The main board encodes the long-edge bands as rule areas F81_RAIL_L / F81_RAIL_R (2.125 mm wide, no footprints, tracks or copper).

Measured on the ordered main board (`R45_owner_routed.kicad_pcb`, pcbnew):
| Zone | Copper (tracks, vias, pours, any layer) | Parts |
|---|---|---|
| Left and right 2.00 mm long-edge bands | none | J9302 (FAR wire lands, bottom side) pads at 1.925 mm from the left edge, so 0.075 mm inside the band; courtyard 1.73 mm. Recorded as "inherited by design" in MECH-FINAL, but the D90 exception audit (B4) found no written reason; see below |
| 4.00 mm connector end | J5001's own host-net fanout (+12V_HOST, +3V3_HOST, HOST_SPI_*, HOST_RST, HOST_DRDY), some inner-layer tracks, AGND pour to 0.226 mm from the end edge | MH7 and MH8 NPTH holes at 1.825 mm from the end (mounting holes, by design); no other part |

The Quest text in our records does not say whether its keep-out covers copper or only parts. Our long-edge bands are clear of both, apart from J9302.

JLC's rails are cut off before the board goes into the MicroLab, so they do not count against the keep-out. What counts is the edge they leave behind: those 2 mm strips are what slide in the MicroLab card guides. After removing the left rail and our own +X tabs, file the nubs flush and check main width <= 43.85 + 0.05 mm at 3 places (Quest allows 43.80 +- 0.2). Keep J9302's solder joints and the 42 AWG wires low and leading inward, away from the left edge.

Add to the JLC message: "On the main board's left (-X) edge, please use as few rail tabs as practical; that edge slides in a card guide and we file the tabs flush."

### Owner clarification (20 Nov ~13:42 PST): the MicroLab keep-out is for components, not traces
- **Long-edge 2.00 mm bands, both faces:** no component placed by JLC and no component courtyard, except **J9302**, the bottom-side land for four hand-soldered 42 AWG wires (pads 0.8 mm, centred 2.325 mm from the left edge; pad outer edge 1.925 mm from the edge, so 0.075 mm inside the band). No trace or via is in either band either.
- **4.00 mm connector end:** only J5001 itself and its two header-stop holes MH7/MH8 (added for the header in W340-W344). Traces are present (J5001 fanout), which the rule allows.
- **J9302 mitigation (no board change):** solder each wire on the inboard half of its pad (x >= 100.8 mm, the pad centre or further in) and lead it inward, so no solder or wire sits within 2.0 mm of the edge. Add a check after step 7: no solder or wire within 2.0 mm of the left edge at J9302 (caliper or loupe).
