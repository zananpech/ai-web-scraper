import csv
import io
import json
from typing import Any, Dict, List

def format_items(items: List[Dict[str, Any]], format_type: str = "json") -> str:
    """Format a list of scraped product item dictionaries as JSON or CSV.
    
    Args:
        items: List of dictionary records.
        format_type: Output format string, either 'json' or 'csv' (case-insensitive).
        
    Returns:
        Formatted string representation.
    """
    normalized_format = (format_type or "json").strip().lower()

    if normalized_format == "json":
        return json.dumps(items, indent=2, ensure_ascii=False)

    if normalized_format == "csv":
        if not items:
            return ""

        # Gather all unique fieldnames across all items
        standard_priority = ["title", "price", "rating"]
        extra_keys = set()
        for item in items:
            for key in item.keys():
                if key not in standard_priority:
                    extra_keys.add(key)

        # Retain standard fields first (if present in any item), followed by sorted extra fields
        fieldnames = [f for f in standard_priority if any(f in item for item in items)]
        fieldnames.extend(sorted(extra_keys))

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()

        for item in items:
            row: Dict[str, Any] = {}
            for field in fieldnames:
                val = item.get(field, "")
                if isinstance(val, list):
                    # Format lists (e.g. tags) cleanly for spreadsheet display
                    row[field] = "; ".join(str(v) for v in val)
                elif isinstance(val, dict):
                    row[field] = json.dumps(val, ensure_ascii=False)
                else:
                    row[field] = "" if val is None else str(val)
            writer.writerow(row)

        return output.getvalue()

    raise ValueError(f"Unsupported format '{format_type}'. Supported formats are 'json' and 'csv'.")
