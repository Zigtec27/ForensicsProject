
import json
import argparse
from pathlib import Path
from collections import defaultdict


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ALLOWED_SCHOOLS = {
    "University of Nebraska-Lincoln",
    "University of Minnesota",
    "University of Minnesota Morris",
    "South Dakota State University",
    "University of Wisconsin-Eau Claire",
    "University of Wisconsin-Whitewater",
    "University of Wisconsin-Madison",
    "University of Nebraska - Kearney",
    "Valley City State University",
    "University of North Dakota",
    "University of Nebraska Omaha",
    "Doane University",
    "North Dakota State University",
    "Concordia University, Nebraska",
    "Concordia - Moorhead",
    "Hastings College",
    "Southwest Minnesota State University",
    "Midland University",
    " Minnesota State University, Mankato",
    "University of South Dakota",
    "University of Northern Iowa",
    "Western Nebraska Community College",
    "University of WI Platteville",
    "Wartburg College",

}

# Placement statistics to aggregate from each competitor's
# overall Career record.
PLACEMENT_FIELDS = [
    "firsts",
    "seconds",
    "thirds",
    "fourths",
    "fifths",
    "sixths",
    "sevenths",
    "finals",
    "final placements",
    "finals points"
]


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def normalize_school(name):
    """Normalize school names for filtering."""
    return name.strip().casefold()


def get_number(data, key):
    """Return a numeric value, defaulting to zero."""
    value = data.get(key, 0)

    if isinstance(value, (int, float)):
        return value

    return 0


def is_competitor(value):
    """Identify competitor records inside a school object."""
    return (
        isinstance(value, dict)
        and isinstance(value.get("Career"), dict)
        and "school" in value
    )


# --------------------------------------------------
# SCHOOL CALCULATOR
# --------------------------------------------------

def calculate_school_rankings(input_file, output_file):

    with open(input_file, "r", encoding="utf-8") as f:
        people_data = json.load(f)

    allowed = {
        normalize_school(school)
        for school in ALLOWED_SCHOOLS
    }

    school_rankings = []

    for school_data in people_data:

        school_name = school_data.get("school", "")

        # Skip schools not on the allowlist.
        if normalize_school(school_name) not in allowed:
            continue

        competitors = [
            value
            for value in school_data.values()
            if is_competitor(value)
        ]

        if not competitors:
            continue

        # ------------------------------------------
        # Initialize school totals
        # ------------------------------------------

        total_elo = 0
        event_elos = defaultdict(float)

        placement_totals = {
            field: 0
            for field in PLACEMENT_FIELDS
        }

        # ------------------------------------------
        # Aggregate competitor statistics
        # ------------------------------------------

        for competitor in competitors:

            career = competitor["Career"]

            # Overall Elo
            total_elo += get_number(career, "elo")

            # Overall placement statistics
            for field in PLACEMENT_FIELDS:
                placement_totals[field] += get_number(
                    career, field
                )

            # Event-specific Elo
            events = competitor.get("events", [])

            for event in events:

                event_data = competitor.get(event, {})
                event_career = event_data.get("Career", {})

                if not isinstance(event_career, dict):
                    continue

                event_elos[event] += get_number(
                    event_career, "elo"
                )

        # ------------------------------------------
        # Build school ranking record
        # ------------------------------------------

        competitor_count = len(competitors)

        average_elo = (
            total_elo / competitor_count
            if competitor_count
            else 0
        )

        scores = {
            "elo": total_elo
        }

        # Add event-specific Elo ratings.
        for event in sorted(event_elos):
            scores[f"{event} elo"] = event_elos[event]

        school_record = {
            "school": school_name,
            "ave": round(average_elo, 2),
            "scores": scores,
            "competitor count": competitor_count,
        }

        # Add overall placement statistics.
        school_record.update(placement_totals)

        school_rankings.append(school_record)

    # ----------------------------------------------
    # Sort schools by overall Elo, highest first
    # ----------------------------------------------

    school_rankings.sort(
        key=lambda school: school["scores"]["elo"],
        reverse=True
    )

    # ----------------------------------------------
    # Write output
    # ----------------------------------------------

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(
            school_rankings,
            f,
            indent=4,
            ensure_ascii=False
        )

    print(f"Processed {len(school_rankings)} schools.")

    for index, school in enumerate(school_rankings, start=1):
        print(
            f"{index}. {school['school']}: "
            f"{school['scores']['elo']} Elo "
            f"({school['competitor count']} competitors)"
        )

    print(f"\nOutput saved to: {output_file}")


# --------------------------------------------------
# COMMAND LINE
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Generate school Elo rankings from individual rankings."
    )

    parser.add_argument(
        "-i",
        "--input",
        default="person_rankings.json",
        help="Input individual rankings JSON file."
    )

    parser.add_argument(
        "-o",
        "--output",
        default="school_rankings.json",
        help="Output school rankings JSON file."
    )

    args = parser.parse_args()

    calculate_school_rankings(
        args.input,
        args.output
    )
