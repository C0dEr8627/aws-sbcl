import os
from datetime import datetime
import time

import requests
from openpyxl import Workbook, load_workbook


# ============================================================
# CONFIGURATION
# ============================================================

API_URL = "https://api.builder.aws.com/cs/search"

# ------------------------------------------------------------
# MASTER FILE
# ------------------------------------------------------------
# This file contains aliases collected from previous runs.
# The program ONLY reads this file for duplicate checking.
#
# IMPORTANT:
# Keep this file in the same directory as this script.
# ------------------------------------------------------------

MASTER_XLSX = "builder_aliases.xlsx"


# ------------------------------------------------------------
# RESULTS PER SEARCH
# ------------------------------------------------------------
# AWS API may return multiple users for a search term.
# We inspect only the first 10 results.
# ------------------------------------------------------------

RESULTS_PER_SEARCH = 10


# ------------------------------------------------------------
# DELAY BETWEEN API REQUESTS
# ------------------------------------------------------------

REQUEST_DELAY = 1


# ============================================================
# SEARCH TERMS
# ============================================================
# Add your search terms here.
#
# The program will:
#
#   1. Search "abhishek"
#   2. Check up to 10 results
#   3. Pick ONE valid alias
#   4. Save it to the NEW XLSX
#   5. Move to "aditya"
#   6. Repeat...
#
# One search term = maximum ONE row.
# ============================================================

SEARCH_TERMS = [
    "Aarush",
    "Aariv",
    "Advay",
    "Aviraj",
    "Anvay",
    "Atharv",
    "Bhargav",
    "Chaitanya",
    "Darshit",
    "Ekansh",
    "Gatik",
    "Hriday",
    "Ivaan",
    "Jash",
    "Kairav",
    "Lakshit",
    "Moksh",
    "Niraj",
    "Pranit",
    "Ronav",
    "Samarth",
    "Shaurya",
    "Tanay",
    "Uday",
    "Vatsal",
    "Zeeshan",
    "Afnan",
    "Aqib",
    "Danish",
    "Faris",
    "Gufran",
    "Hammad",
    "Izaan",
    "Jibran",
    "Kaysan",
    "Mairaj",
    "Nahil",
    "Osama",
    "Qasim",
    "Rahil",
    "Aarohi",
    "Aashna",
    "Amaya",
    "Anushree",
    "Bhavika",
    "Charvi",
    "Disha",
    "Gargi",
    "Ishani",
    "Jhanvi",
]

# ============================================================
# CREATE NEW OUTPUT FILE
# ============================================================

def create_output_workbook():
    """
    Create a brand-new XLSX file for the current run.

    The filename contains the current date and time so every
    execution creates a separate file.
    """

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    output_file = (
        f"builder_aliases_{timestamp}.xlsx"
    )

    workbook = Workbook()
    worksheet = workbook.active

    worksheet.title = "Builder Aliases"

    # Only these two columns are stored.
    worksheet.append([
        "Name",
        "Alias",
    ])

    # Column widths
    worksheet.column_dimensions["A"].width = 30
    worksheet.column_dimensions["B"].width = 35

    # Freeze header row
    worksheet.freeze_panes = "A2"

    # Enable filter
    worksheet.auto_filter.ref = "A1:B1"

    workbook.save(output_file)
    workbook.close()

    print(
        f"\nCreated new output file:"
    )
    print(
        f"  {output_file}"
    )

    return output_file


# ============================================================
# LOAD EXISTING ALIASES
# ============================================================

def load_existing_aliases(xlsx_file):
    """
    Read aliases from the master XLSX file.

    These aliases will NOT be selected again.

    Duplicate checking is case-insensitive.

    Example:

        Abid123
        abid123
        ABID123

    are treated as the same alias.
    """

    existing_aliases = set()

    # ---------------------------------------------------------
    # Master file doesn't exist
    # ---------------------------------------------------------

    if not os.path.exists(xlsx_file):

        print(
            f"\nMaster file '{xlsx_file}' "
            f"was not found."
        )

        print(
            "No previous aliases will be skipped."
        )

        return existing_aliases

    # ---------------------------------------------------------
    # Open master XLSX
    # ---------------------------------------------------------

    try:

        workbook = load_workbook(
            xlsx_file,
            read_only=True,
        )

        worksheet = workbook.active

        # -----------------------------------------------------
        # Find the Alias column
        # -----------------------------------------------------

        headers = {}

        for column_number, cell in enumerate(
            worksheet[1],
            start=1,
        ):

            if cell.value:

                header = (
                    str(cell.value)
                    .strip()
                    .lower()
                )

                headers[header] = column_number

        alias_column = headers.get("alias")

        if alias_column is None:

            workbook.close()

            raise ValueError(
                f"Could not find an 'Alias' column "
                f"in '{xlsx_file}'."
            )

        # -----------------------------------------------------
        # Read every alias
        # -----------------------------------------------------

        for row in worksheet.iter_rows(
            min_row=2,
            values_only=True,
        ):

            alias = row[alias_column - 1]

            if alias:

                alias = (
                    str(alias)
                    .strip()
                    .lower()
                )

                if alias:
                    existing_aliases.add(alias)

        workbook.close()

        print(
            f"\nLoaded {len(existing_aliases)} "
            f"existing alias(es) from:"
        )

        print(
            f"  {xlsx_file}"
        )

    except Exception as e:

        print(
            f"\nFailed to read master XLSX:"
        )

        print(
            f"  {e}"
        )

    return existing_aliases


# ============================================================
# AWS BUILDER API
# ============================================================

def fetch_builder_aliases(
    search_term,
    next_token="5",
):
    """
    Search AWS Builder Center for a search term.

    Returns the USER results returned by the API.
    """

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    }

    payload = {
        "locale": "en",
        "search": search_term,
        "categories": [
            {
                "category": "USER",
                "nextToken": next_token,
            }
        ],
    }

    try:

        print(
            f"\nSearching AWS Builder API for:"
        )

        print(
            f"  '{search_term}'"
        )

        response = requests.post(
            API_URL,
            headers=headers,
            json=payload,
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        user_category = (
            data
            .get("categories", {})
            .get("USER", {})
        )

        feed_contents = (
            user_category
            .get("feedContents", [])
        )

        return feed_contents

    except requests.exceptions.RequestException as e:

        print(
            f"API request failed:"
        )

        print(
            f"  {e}"
        )

        return []

    except ValueError as e:

        print(
            f"Failed to parse API response:"
        )

        print(
            f"  {e}"
        )

        return []


# ============================================================
# FIND ONE VALID ALIAS
# ============================================================

def find_one_valid_alias(
    feed_contents,
    existing_aliases,
):
    """
    Find ONE valid alias from the API results.

    Rules:

    1. Alias must exist.
    2. Must not be an AWS employee.
    3. Must not already exist in the master XLSX.
    4. Must not already have been selected during
       the current run.
    """

    # This set is for duplicates inside the current
    # API response.
    seen_aliases = set()

    for user in feed_contents:

        # -----------------------------------------------------
        # Get alias
        # -----------------------------------------------------

        alias = user.get("alias")

        if not alias:
            continue

        alias = str(alias).strip()

        if not alias:
            continue

        alias_key = alias.lower()

        # -----------------------------------------------------
        # Skip AWS employees
        # -----------------------------------------------------

        is_employee = user.get(
            "isAmazonEmployee",
            False,
        )

        if is_employee:

            print(
                f"  Skipping AWS employee:"
                f" @{alias}"
            )

            continue

        # -----------------------------------------------------
        # Skip aliases from master XLSX
        # -----------------------------------------------------

        if alias_key in existing_aliases:

            print(
                f"  Skipping existing alias:"
                f" @{alias}"
            )

            continue

        # -----------------------------------------------------
        # Skip duplicate API result
        # -----------------------------------------------------

        if alias_key in seen_aliases:
            continue

        seen_aliases.add(alias_key)

        # -----------------------------------------------------
        # Get display name
        # -----------------------------------------------------

        name = user.get(
            "preferredName",
            "N/A",
        )

        name = str(name).strip()

        if not name:
            name = "N/A"

        # -----------------------------------------------------
        # Found valid alias
        # -----------------------------------------------------

        return {
            "name": name,
            "alias": alias,
        }

    return None


# ============================================================
# PROCESS ONE SEARCH TERM
# ============================================================

def process_search_term(
    search_term,
    existing_aliases,
):
    """
    Search one term and return ONE valid result.
    """

    feed_contents = fetch_builder_aliases(
        search_term=search_term,
    )

    if not feed_contents:

        print(
            f"  No results found."
        )

        return None

    print(
        f"  API returned "
        f"{len(feed_contents)} result(s)."
    )

    # ---------------------------------------------------------
    # Only inspect first 10 results
    # ---------------------------------------------------------

    feed_contents = feed_contents[
        :RESULTS_PER_SEARCH
    ]

    result = find_one_valid_alias(
        feed_contents,
        existing_aliases,
    )

    if result is None:

        print(
            f"  No new valid alias found."
        )

        return None

    return result


# ============================================================
# APPEND RESULT TO CURRENT RUN FILE
# ============================================================

def append_result_to_xlsx(
    xlsx_file,
    name,
    alias,
):
    """
    Append one result to the XLSX created for this run.
    """

    workbook = load_workbook(
        xlsx_file
    )

    worksheet = workbook.active

    worksheet.append([
        name,
        alias,
    ])

    workbook.save(xlsx_file)
    workbook.close()

    print(
        f"  SAVED:"
        f" {name} | @{alias}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 65)

    print(
        "AWS BUILDER CENTER ALIAS FINDER"
    )

    print("=" * 65)

    print(
        f"\nSearch terms:"
        f" {len(SEARCH_TERMS)}"
    )

    print(
        f"Master file:"
        f" {MASTER_XLSX}"
    )

    # ---------------------------------------------------------
    # 1. Read aliases from existing master file
    # ---------------------------------------------------------
    #
    # IMPORTANT:
    # This happens BEFORE creating the new file.
    #
    # builder_aliases.xlsx is only used for duplicate checking.
    # ---------------------------------------------------------

    existing_aliases = load_existing_aliases(
        MASTER_XLSX
    )

    # ---------------------------------------------------------
    # 2. Create a completely NEW XLSX for this run
    # ---------------------------------------------------------

    output_file = create_output_workbook()

    # ---------------------------------------------------------
    # 3. Track aliases found during this run
    # ---------------------------------------------------------

    run_aliases = set()

    successful = 0
    failed = 0

    # ---------------------------------------------------------
    # 4. Process search terms one by one
    # ---------------------------------------------------------

    for index, search_term in enumerate(
        SEARCH_TERMS,
        start=1,
    ):

        search_term = str(
            search_term
        ).strip()

        if not search_term:
            continue

        print("\n")
        print("-" * 65)

        print(
            f"SEARCH {index}/{len(SEARCH_TERMS)}"
        )

        print(
            f"Search term: '{search_term}'"
        )

        print("-" * 65)

        # -----------------------------------------------------
        # Search
        # -----------------------------------------------------

        result = process_search_term(
            search_term,
            existing_aliases | run_aliases,
        )

        # -----------------------------------------------------
        # No valid result
        # -----------------------------------------------------

        if result is None:

            failed += 1

        # -----------------------------------------------------
        # Valid result
        # -----------------------------------------------------

        else:

            alias = result["alias"]
            alias_key = alias.lower()

            # -------------------------------------------------
            # Extra safety check
            # -------------------------------------------------

            if alias_key in existing_aliases:

                print(
                    f"  Duplicate detected."
                    f" Skipping @{alias}"
                )

            elif alias_key in run_aliases:

                print(
                    f"  Duplicate found in this run."
                    f" Skipping @{alias}"
                )

            else:

                # ---------------------------------------------
                # Save one row
                # ---------------------------------------------

                append_result_to_xlsx(
                    xlsx_file=output_file,
                    name=result["name"],
                    alias=alias,
                )

                # ---------------------------------------------
                # Add to current-run duplicate set
                # ---------------------------------------------

                run_aliases.add(
                    alias_key
                )

                successful += 1

        # -----------------------------------------------------
        # Wait before next request
        # -----------------------------------------------------

        if index < len(SEARCH_TERMS):

            time.sleep(
                REQUEST_DELAY
            )

    # =========================================================
    # FINAL SUMMARY
    # =========================================================

    print("\n")
    print("=" * 65)

    print(
        "PROCESS COMPLETED"
    )

    print("=" * 65)

    print(
        f"Search terms processed : "
        f"{len(SEARCH_TERMS)}"
    )

    print(
        f"New aliases found      : "
        f"{successful}"
    )

    print(
        f"No usable result       : "
        f"{failed}"
    )

    print(
        f"Aliases in master file : "
        f"{len(existing_aliases)}"
    )

    print(
        f"Aliases in this run    : "
        f"{len(run_aliases)}"
    )

    print(
        "\nNew output file:"
    )

    print(
        os.path.abspath(output_file)
    )

    print("=" * 65)


if __name__ == "__main__":
    main()