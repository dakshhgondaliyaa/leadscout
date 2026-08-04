import csv
import os

FIELDNAMES = [
    "Name",
    "Category",
    "Address",
    "Phone",
    "Website",
    "Email",
    "LinkedIn",
    "Source",
    "Contact Name",
    "Contact Title",
    "Contact Email",
    "Contact Email Confidence",
    "Contact Source"
]

def write_csv(data, filepath):
    """
    Writes a list of dictionaries to a CSV file.
    Creates parent directories if they don't exist.
    """
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    
    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        
        for row in data:
            # Map internal keys to CSV headers, ensuring they match exactly
            mapped_row = {
                "Name": row.get("name", ""),
                "Category": row.get("category", ""),
                "Address": row.get("address", ""),
                "Phone": row.get("phone", ""),
                "Website": row.get("website", ""),
                "Email": row.get("email", ""),
                "LinkedIn": row.get("linkedin", ""),
                "Source": row.get("source", ""),
                "Contact Name": row.get("Contact Name", ""),
                "Contact Title": row.get("Contact Title", ""),
                "Contact Email": row.get("Contact Email", ""),
                "Contact Email Confidence": row.get("Contact Email Confidence", ""),
                "Contact Source": row.get("Contact Source", "")
            }
            writer.writerow(mapped_row)

    print(f"Successfully wrote {len(data)} records to {filepath}")
