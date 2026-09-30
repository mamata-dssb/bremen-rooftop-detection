"""
Turn predicted rooftop polygons into total roof area and annual solar energy.

Every number here is an ASSUMPTION and every one must be replaced with a sourced
value before the report. Do not present these placeholders as results.
Get the specific yield for Bremen from PVGIS (https://re.jrc.ec.europa.eu/pvg_tools/)
and cite it.

Usage:
    python src/solar_potential.py --areas results/roof_areas.csv
"""

import argparse

import pandas as pd

# ---------------------------------------------------------------------------
# ASSUMPTIONS - replace each with a cited value before writing the report
# ---------------------------------------------------------------------------
USABLE_FRACTION = 0.70      # share of roof surface that can actually carry panels
                            # (chimneys, windows, shading, edge clearance, orientation)
KWP_PER_M2 = 0.20           # installed peak power per usable square metre
SPECIFIC_YIELD = None       # kWh per kWp per year for Bremen - GET THIS FROM PVGIS
PITCH_FACTOR = 1.0          # 1.0 = footprint area. A pitched roof has more surface than
                            # its footprint; ask Stefano whether he wants this corrected.


def compute(total_footprint_m2: float) -> dict:
    if SPECIFIC_YIELD is None:
        raise SystemExit(
            "SPECIFIC_YIELD is not set.\n"
            "Look up the annual specific yield for Bremen on PVGIS and put the value "
            "(kWh/kWp/year) in this file, with the source in the report."
        )

    roof_surface = total_footprint_m2 * PITCH_FACTOR
    usable = roof_surface * USABLE_FRACTION
    capacity_kwp = usable * KWP_PER_M2
    annual_kwh = capacity_kwp * SPECIFIC_YIELD

    return {
        "footprint_area_m2": total_footprint_m2,
        "roof_surface_m2": roof_surface,
        "usable_area_m2": usable,
        "installed_capacity_kwp": capacity_kwp,
        "annual_generation_kwh": annual_kwh,
        "annual_generation_gwh": annual_kwh / 1e6,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--areas", required=True, help="CSV with one row per predicted building, column area_m2")
    args = parser.parse_args()

    df = pd.read_csv(args.areas)
    if "area_m2" not in df.columns:
        raise SystemExit("CSV must have an 'area_m2' column")

    total = df["area_m2"].sum()
    print(f"{len(df)} buildings, total footprint {total:,.0f} m2")

    for key, value in compute(total).items():
        print(f"  {key:28s} {value:,.1f}")


if __name__ == "__main__":
    main()
