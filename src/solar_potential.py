"""
Turn rooftop footprint area into installed capacity and annual solar energy.

INPUT
-----
The MERGED footprint from compute_area.py, not the summed one. Summing the
per-polygon areas counts overlapping polygons twice and gives 29.990 km2 instead
of 27.143 km2, which would overstate the result by 10.5%. The default below is
the merged figure that compute_area.py reports.

THE TWO LOOKED-UP NUMBERS
-------------------------
Both were looked up on 18 November 2026 and both are cited.

Panel power density, 0.2202 kWp/m2:
    Jinko Tiger Neo JKM440N-54HL4R-B, 440 W, 1762 x 1134 x 30 mm, 22.02% module
    efficiency, 22 kg. Datasheet JKM425-445N-54HL4R-B-F1.1C1.2-EN.
    1.762 m x 1.134 m = 1.9981 m2, and 0.440 kW / 1.9981 m2 = 0.2202 kWp/m2.
    This equals the quoted 22.02% module efficiency, as it must: efficiency is
    power per square metre at the 1000 W/m2 standard test condition. The two
    agreeing is the check that the figure is right.

Specific yield, 998 kWh/kWp/year free-standing and 966 building-integrated:
    PVGIS 5.3, PVcalc endpoint, 18 November 2026.
    Location 53.0793 N, 8.8017 E, elevation 17 m (Bremen).
    1 kWp crystalline silicon, 14% system loss, slope and azimuth optimised.
    Radiation database PVGIS-SARAH3, meteorology ERA5, years 2005 to 2023,
    horizon shadows included from the DEM.

    free-standing          E_y 998.45 kWh/y, SD 53.78, optimal slope 40 deg,
                           azimuth -4 deg, total loss 19.91%
    building-integrated    E_y 965.59 kWh/y, SD 51.02, optimal slope 39 deg,
                           azimuth -4 deg, total loss 22.55%

    Free-standing is the default here. Rooftop retrofits sit on rails with an
    air gap behind the panel, which is what PVGIS means by free-standing.
    Building-integrated means built into the building skin, so the panel runs
    hotter: its temperature loss is 8.77% against 5.66%. Both are reported.

WHY COVERAGE IS A RANGE
-----------------------
The project owner's instruction (Stefano Pinto, 30 Sept 2026) is to assume every
roof is fully suitable, so 100% is reported. That is a theoretical ceiling, not
a forecast. No real roof is fully covered: chimneys, windows, dormers, walkways,
edge clearance, shading and north-facing slopes all remove area. The coverage
column exists so the ceiling is never mistaken for an estimate.

The area is a 2D footprint. A pitched roof's surface is larger by 1/cos(pitch),
but only its sun-facing slope is usable, so the footprint is the closer proxy
for usable area. This is stated as a limitation rather than corrected with a
pitch angle that cannot be measured from a straight-down photo.

Usage:
    python src/solar_potential.py
    python src/solar_potential.py --footprint-m2 4037863 --label "predicted only"
"""

import argparse

MERGED_FOOTPRINT_M2 = 27_142_874.0

MODULE_LENGTH_M = 1.762
MODULE_WIDTH_M = 1.134
MODULE_POWER_KW = 0.440

SPECIFIC_YIELD = {
    "free-standing": 998.45,
    "building-integrated": 965.59,
}

COVERAGE = [1.00, 0.70, 0.50, 0.30]


def power_density_kwp_per_m2() -> float:
    return MODULE_POWER_KW / (MODULE_LENGTH_M * MODULE_WIDTH_M)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--footprint-m2", type=float, default=MERGED_FOOTPRINT_M2,
                        help="merged rooftop footprint in m2, from compute_area.py")
    parser.add_argument("--label", default="all 53,830 chips",
                        help="what the footprint covers, for the printout")
    args = parser.parse_args()

    density = power_density_kwp_per_m2()
    module_area = MODULE_LENGTH_M * MODULE_WIDTH_M

    print(f"module         {MODULE_LENGTH_M} x {MODULE_WIDTH_M} m = "
          f"{module_area:.4f} m2 at {MODULE_POWER_KW * 1000:.0f} W")
    print(f"power density  {density:.4f} kWp/m2 "
          f"({density * 100:.2f}% module efficiency)")
    print(f"footprint      {args.footprint_m2:,.0f} m2 = "
          f"{args.footprint_m2 / 1e6:.3f} km2  ({args.label})")

    print(f"\n{'mounting':<22}{'coverage':>10}{'capacity GWp':>15}{'energy TWh/y':>15}")
    print("-" * 62)
    for mounting, yield_kwh in SPECIFIC_YIELD.items():
        for coverage in COVERAGE:
            capacity_kwp = args.footprint_m2 * coverage * density
            energy_kwh = capacity_kwp * yield_kwh
            print(f"{mounting:<22}{coverage:>9.0%}{capacity_kwp / 1e6:>15.3f}"
                  f"{energy_kwh / 1e9:>15.3f}")
        print()

    headline = args.footprint_m2 * density * SPECIFIC_YIELD["free-standing"]
    print(f"Reported figure, 100% coverage and free-standing mounting, as the "
          f"project owner specified:")
    print(f"  {args.footprint_m2 * density / 1e6:.3f} GWp installed, "
          f"{headline / 1e9:.3f} TWh per year")
    print("\nThis is the ceiling for the area actually analysed. It is not a "
          "city-wide figure and not a forecast.")


if __name__ == "__main__":
    main()
