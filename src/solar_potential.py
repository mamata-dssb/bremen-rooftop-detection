"""
Turn rooftop area into installed capacity and annual solar energy.

The project owner's instruction (Stefano Pinto, 30 Sept 2026): assume every roof
is perfectly suitable for solar panels. Anything beyond that is optional extra
work. So USABLE_FRACTION is 1.0 by default.

The two remaining numbers are ours to choose and to justify. They must be
replaced with cited values before the report - the script refuses to run until
SPECIFIC_YIELD is set, so nobody can accidentally publish a made-up figure.

Usage:
    python src/solar_potential.py --areas results/roof_areas.csv
"""

import argparse

import pandas as pd

# ---------------------------------------------------------------------------
# ASSUMPTIONS
# ---------------------------------------------------------------------------

USABLE_FRACTION = 1.00
# 1.0 per the project owner's instruction: treat every roof as fully usable.
# A realistic value is lower (chimneys, windows, shading, orientation, edge
# clearance). If you also report a realistic scenario, cite the source for it.

KWP_PER_M2 = None
# Installed peak power per square metre of panel area.
# Look up a current commercial module: divide its rated power (W) by its
# physical area (m2), and cite the datasheet.

SPECIFIC_YIELD = None
# Annual energy per installed kWp, in kWh/kWp/year, for Bremen.
# Get this from PVGIS: https://re.jrc.ec.europa.eu/pvg_tools/
# Record the location, tilt, azimuth and database version you used.


def compute(total_footprint_m2: float) -> dict:
    missing = [n for n, v in [("KWP_PER_M2", KWP_PER_M2),
                              ("SPECIFIC_YIELD", SPECIFIC_YIELD)] if v is None]
    if missing:
        raise SystemExit(
            f"Not set: {', '.join(missing)}.\n"
            "These decide the final energy number. Look them up, put the values "
            "in this file, and cite the sources in the report. This script will "
            "not invent them."
        )

    usable = total_footprint_m2 * USABLE_FRACTION
    capacity_kwp = usable * KWP_PER_M2
    annual_kwh = capacity_kwp * SPECIFIC_YIELD

    return {
        "footprint_area_m2": total_footprint_m2,
        "usable_area_m2": usable,
        "installed_capacity_kwp": capacity_kwp,
        "annual_generation_kwh": annual_kwh,
        "annual_generation_gwh": annual_kwh / 1e6,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--areas", required=True,
                        help="CSV from compute_area.py, needs an area_m2 column")
    args = parser.parse_args()

    df = pd.read_csv(args.areas)
    if "area_m2" not in df.columns:
        raise SystemExit("CSV must have an 'area_m2' column")

    total = df["area_m2"].sum()
    print(f"{len(df):,} roof polygons, total footprint {total:,.0f} m2 "
          f"({total/1e6:.3f} km2)\n")

    for key, value in compute(total).items():
        print(f"  {key:26s} {value:>18,.1f}")

    print("\nEvery number above depends on the assumptions at the top of this "
          "file. State them, with sources, wherever the result is reported.")


if __name__ == "__main__":
    main()
