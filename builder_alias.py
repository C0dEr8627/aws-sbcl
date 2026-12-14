import csv
import requests


API_URL = "https://api.builder.aws.com/cs/search"

# CSV containing aliases that are already added or invalid
EXISTING_ALIASES_CSV = "existing_aliases.csv"

# Optional: save the pending aliases here
OUTPUT_CSV = "pending_aliases.csv"


def load_existing_aliases(csv_file):
    """
    Load aliases from the existing/invalid aliases CSV.

    Expected CSV format:

        alias
        abid.123
        john.doe
        jane.smith
    """

    existing_aliases = set()

    try:
        with open(csv_file, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            if not reader.fieldnames:
                print(f"CSV file '{csv_file}' has no header.")
                return existing_aliases

            # Find the alias column case-insensitively
            alias_column = None

            for column in reader.fieldnames:
                if column.strip().lower() == "alias":
                    alias_column = column
                    break

            if alias_column is None:
                raise ValueError(
                    f"Could not find an 'alias' column in '{csv_file}'. "
                    f"Available columns: {reader.fieldnames}"
                )

            for row in reader:
                alias = row.get(alias_column)

                if alias:
                    alias = alias.strip().lower()

                    if alias:
                        existing_aliases.add(alias)

        print(
            f"Loaded {len(existing_aliases)} existing/invalid aliases "
            f"from '{csv_file}'."
        )

    except FileNotFoundError:
        print(
            f"CSV file '{csv_file}' was not found. "
            "Continuing with an empty existing-alias list."
        )

    return existing_aliases


def fetch_builder_aliases(search_term, next_token="5"):
    """
    Fetch builders matching the search term from the AWS Builder API.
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
            f"\nSearching AWS Builder API for: '{search_term}'..."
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
            data.get("categories", {})
            .get("USER", {})
        )

        feed_contents = user_category.get("feedContents", [])

        return feed_contents

    except requests.exceptions.RequestException as e:
        print(f"API request failed: {e}")
        return []

    except ValueError as e:
        print(f"Failed to parse API response as JSON: {e}")
        return []


def filter_pending_aliases(feed_contents, existing_aliases):
    """
    Filter API results to keep only:

    - Non-AWS employees
    - Aliases not already present in the CSV
    - Unique aliases
    """

    pending_aliases = []
    seen_aliases = set()

    for user in feed_contents:
        alias = user.get("alias")

        if not alias:
            continue

        alias = alias.strip()
        alias_key = alias.lower()

        # Ignore AWS employees
        is_employee = user.get("isAmazonEmployee", False)

        if is_employee:
            continue

        # Ignore aliases already in the CSV
        if alias_key in existing_aliases:
            continue

        # Ignore duplicates returned by the API
        if alias_key in seen_aliases:
            continue

        seen_aliases.add(alias_key)

        pending_aliases.append({
            "name": user.get("preferredName", "N/A"),
            "alias": alias,
        })

    return pending_aliases


def save_pending_aliases(pending_aliases, output_file):
    """
    Save pending aliases to a CSV file with 2 columns: name and alias.
    """

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        fieldnames = [
            "name",
            "alias",
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(pending_aliases)

    print(
        f"\nSaved {len(pending_aliases)} pending aliases "
        f"to '{output_file}'."
    )


def main():
    search_term = "abid.231446.it"
    next_token = "5"

    # ---------------------------------------------------------
    # 1. Load aliases that are already added or invalid
    # ---------------------------------------------------------
    existing_aliases = load_existing_aliases(
        EXISTING_ALIASES_CSV
    )

    # ---------------------------------------------------------
    # 2. Fetch builders from AWS Builder API
    # ---------------------------------------------------------
    feed_contents = fetch_builder_aliases(
        search_term=search_term,
        next_token=next_token,
    )

    if not feed_contents:
        print("\nNo builders found.")
        return

    print(
        f"\nAPI returned {len(feed_contents)} builder result(s)."
    )

    # ---------------------------------------------------------
    # 3. Filter the results
    # ---------------------------------------------------------
    pending_aliases = filter_pending_aliases(
        feed_contents,
        existing_aliases,
    )

    # ---------------------------------------------------------
    # 4. Display pending aliases
    # ---------------------------------------------------------
    if not pending_aliases:
        print(
            "\nNo pending non-employee aliases found."
        )
        return

    print(
        f"\n--- Found {len(pending_aliases)} "
        f"Pending Non-Employee Builders ---\n"
    )

    for user in pending_aliases:
        print(
            f"Name: {user['name']:<25} | "
            f"Alias: {user['alias']:<20}"
        )

    # ---------------------------------------------------------
    # 5. Save the filtered results
    # ---------------------------------------------------------
    save_pending_aliases(
        pending_aliases,
        OUTPUT_CSV,
    )


if __name__ == "__main__":
    main()