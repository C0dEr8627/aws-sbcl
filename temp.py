import os
import time

import requests
from openpyxl import Workbook, load_workbook


# ============================================================
# CONFIGURATION
# ============================================================

API_URL = "https://api.builder.aws.com/cs/search"

# Existing results will be read from this file
OUTPUT_XLSX = "builder_aliases.xlsx"

# Number of API results to consider for each search term
RESULTS_PER_SEARCH = 10

# Delay between searches, in seconds
REQUEST_DELAY = 1


# ============================================================
# SEARCH TERMS
# ============================================================
# Add as many names/search terms as you want here.
#
# Example:
# SEARCH_TERMS = [
#     "abid",
#     "umar",
#     "rahul",
#     "priya",
#     ...
# ]

SEARCH_TERMS = [
    "abhishek",
    "aditya",
    "ajay",
    "alok",
    "anil",
    "ashwin",
]


# ============================================================
# XLSX FUNCTIONS
# ============================================================

def load_existing_aliases(xlsx_file):
    """
    Load aliases already present in the XLSX file.

    The aliases are stored in memory as lowercase values so that
    duplicate checking is case-insensitive.
    """

    existing_aliases = set()

    if not os.path.exists(xlsx_file):
        print(
            f"\n'{xlsx_file}' does not exist yet."
        )
        print(
            "A new XLSX file will be created."
        )
        return existing_aliases

    try:
        workbook = load_workbook(
            xlsx_file,
            read_only=True,
        )

        worksheet = workbook.active

        headers = {}

        for column_number, cell in enumerate(
            worksheet[1],
            start=1,
        ):
            if cell.value:
                headers[
                    str(cell.value).strip().lower()
                ] = column_number

        alias_column = headers.get("alias")

        if alias_column is None:
            workbook.close()

            raise ValueError(
                f"Could not find an 'Alias' column "
                f"in '{xlsx_file}'."
            )

        for row in worksheet.iter_rows(
            min_row=2,
            values_only=True,
        ):
            alias = row[alias_column - 1]

            if alias:
                alias = str(alias).strip().lower()

                if alias:
                    existing_aliases.add(alias)

        workbook.close()

        print(
            f"\nLoaded {len(existing_aliases)} "
            f"existing alias(es) from '{xlsx_file}'."
        )

    except Exception as e:
        print(
            f"\nFailed to read '{xlsx_file}': {e}"
        )

    return existing_aliases


def create_workbook_if_needed(xlsx_file):
    """
    Create the XLSX file if it does not already exist.
    """

    if os.path.exists(xlsx_file):
        return

    workbook = Workbook()
    worksheet = workbook.active

    worksheet.title = "Builder Aliases"

    worksheet.append([
        "Name",
        "Alias",
    ])

    # Make columns readable
    worksheet.column_dimensions["A"].width = 25
    worksheet.column_dimensions["B"].width = 30
    worksheet.column_dimensions["C"].width = 30
    worksheet.column_dimensions["D"].width = 60

    workbook.save(xlsx_file)

    print(
        f"\nCreated new XLSX file: '{xlsx_file}'"
    )


def append_result_to_xlsx(
    xlsx_file,
    search_term,
    name,
    alias,
):
    """
    Append one result to the existing XLSX file.
    """

    workbook = load_workbook(xlsx_file)
    worksheet = workbook.active

    profile_url = (
        f"https://builder.aws.com/community/@{alias}"
    )

    worksheet.append([
        search_term,
        name,
        alias,
        profile_url,
    ])

    workbook.save(xlsx_file)
    workbook.close()

    print(
        f"Saved: {name} | @{alias}"
    )


# ============================================================
# AWS BUILDER API
# ============================================================

def fetch_builder_aliases(
    search_term,
    next_token="5",
):
    """
    Search AWS Builder Center for the supplied search term.

    Returns the USER feed contents returned by the API.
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
            f"\nSearching AWS Builder API for: "
            f"'{search_term}'..."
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
            f"API request failed: {e}"
        )
        return []

    except ValueError as e:
        print(
            f"Failed to parse API response: {e}"
        )
        return []


# ============================================================
# RESULT FILTERING
# ============================================================

def find_one_valid_alias(
    feed_contents,
    existing_aliases,
):
    """
    From the API results, find ONE usable alias.

    Rules:
    - Must have an alias
    - Must not be an AWS employee
    - Must not already exist in the XLSX
    - Must not be duplicated in the current API response
    """

    seen_aliases = set()

    for user in feed_contents:

        alias = user.get("alias")

        if not alias:
            continue

        alias = str(alias).strip()

        if not alias:
            continue

        alias_key = alias.lower()

        # ----------------------------------------------------
        # Ignore AWS employees
        # ----------------------------------------------------

        is_employee = user.get(
            "isAmazonEmployee",
            False,
        )

        if is_employee:
            print(
                f"Skipping AWS employee: @{alias}"
            )
            continue

        # ----------------------------------------------------
        # Ignore aliases already in XLSX
        # ----------------------------------------------------

        if alias_key in existing_aliases:
            print(
                f"Skipping existing alias: @{alias}"
            )
            continue

        # ----------------------------------------------------
        # Ignore duplicates in API response
        # ----------------------------------------------------

        if alias_key in seen_aliases:
            continue

        seen_aliases.add(alias_key)

        name = user.get(
            "preferredName",
            "N/A",
        )

        return {
            "name": str(name).strip(),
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
            f"No results found for "
            f"'{search_term}'."
        )
        return None

    print(
        f"API returned "
        f"{len(feed_contents)} result(s) "
        f"for '{search_term}'."
    )

    # Only consider the first 10 results
    feed_contents = feed_contents[
        :RESULTS_PER_SEARCH
    ]

    result = find_one_valid_alias(
        feed_contents,
        existing_aliases,
    )

    if result is None:
        print(
            f"No valid new alias found for "
            f"'{search_term}'."
        )
        return None

    return result


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 60)
    print("AWS BUILDER CENTER ALIAS FINDER")
    print("=" * 60)

    print(
        f"\nSearch terms to process: "
        f"{len(SEARCH_TERMS)}"
    )

    print(
        f"Output file: {OUTPUT_XLSX}"
    )

    # ---------------------------------------------------------
    # 1. Create XLSX if it doesn't exist
    # ---------------------------------------------------------

    create_workbook_if_needed(
        OUTPUT_XLSX
    )

    # ---------------------------------------------------------
    # 2. Load aliases already saved
    # ---------------------------------------------------------

    existing_aliases = load_existing_aliases(
        OUTPUT_XLSX
    )

    # ---------------------------------------------------------
    # 3. Process every search term
    # ---------------------------------------------------------

    successful = 0
    failed = 0
    skipped = 0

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
        print("-" * 60)

        print(
            f"SEARCH {index}/{len(SEARCH_TERMS)}"
        )

        print(
            f"Search term: '{search_term}'"
        )

        print("-" * 60)

        # -----------------------------------------------------
        # Search for this term
        # -----------------------------------------------------

        result = process_search_term(
            search_term,
            existing_aliases,
        )

        if result is None:
            failed += 1

        else:

            # -------------------------------------------------
            # Save exactly ONE row for this search term
            # -------------------------------------------------

            append_result_to_xlsx(
                xlsx_file=OUTPUT_XLSX,
                search_term=search_term,
                name=result["name"],
                alias=result["alias"],
            )

            # Add immediately to our in-memory set so that
            # another search term in the same run cannot
            # select the same alias.
            existing_aliases.add(
                result["alias"].lower()
            )

            successful += 1

        # -----------------------------------------------------
        # Delay before next request
        # -----------------------------------------------------

        if index < len(SEARCH_TERMS):
            time.sleep(REQUEST_DELAY)

    # ---------------------------------------------------------
    # 4. Final summary
    # ---------------------------------------------------------

    print("\n")
    print("=" * 60)
    print("PROCESS COMPLETED")
    print("=" * 60)

    print(
        f"Total search terms : {len(SEARCH_TERMS)}"
    )

    print(
        f"Rows added         : {successful}"
    )

    print(
        f"No usable result   : {failed}"
    )

    print(
        f"\nOutput file:"
    )

    print(
        os.path.abspath(OUTPUT_XLSX)
    )

    print("=" * 60)


if __name__ == "__main__":
    main()