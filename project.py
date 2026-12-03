import csv
from datetime import date
import re
from fpdf import FPDF


def main():
    catalog = load_catalog("catalog.csv")
    if not catalog:
        print("Error: Could not load catalog.csv.")
        return

    print("=== TECHNICAL SERVICES QUOTE GENERATOR ===")
    client_name = input("Client Name: ").strip()
    if not client_name:
        client_name = "General Client"

    selected_items = []
    while True:
        print("\nAvailable Catalog:")
        for code, item in catalog.items():
            print(f"  [{code}] {item['description']} - ${item['unit_price']:.2f}")

        choice = input("\nEnter item code (or 'DONE' to finish): ").strip().upper()
        if choice == "DONE":
            break
        if choice not in catalog:
            print("Invalid code. Please try again.")
            continue

        try:
            qty = int(input(f"Quantity for {choice}: ").strip())
            if qty <= 0:
                raise ValueError
        except ValueError:
            print("Quantity must be a positive integer.")
            continue

        selected_items.append({
            "code": choice,
            "description": catalog[choice]["description"],
            "unit_price": catalog[choice]["unit_price"],
            "quantity": qty,
        })
        print(f"Added {qty}x {catalog[choice]['description']}.")

    if not selected_items:
        print("No items selected. Quote cancelled.")
        return

    try:
        discount_input = input("Discount percentage (0-100, default 0): ").strip()
        discount_rate = float(discount_input) / 100 if discount_input else 0.0
        if not 0.0 <= discount_rate <= 1.0:
            discount_rate = 0.0
    except ValueError:
        discount_rate = 0.0

    totals = calculate_totals(selected_items, discount_rate=discount_rate, tax_rate=0.15)
    quote_id = generate_quote_id(client_name)
    quote_data = {
        "quote_id": quote_id,
        "client_name": client_name,
        "date": date.today().isoformat(),
        "items": selected_items,
        "totals": totals,
    }

    pdf_file = export_pdf(quote_data, filename=f"{quote_id}.pdf")
    print(f"\nQuote generated successfully: {pdf_file}")
    print(f"Total (incl. 15% VAT): ${totals['total']:.2f}")


def load_catalog(filepath: str) -> dict:
    """Read products and services from a CSV file into a dictionary keyed by code."""
    catalog = {}
    try:
        with open(filepath, mode="r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                code = row["code"].strip().upper()
                catalog[code] = {
                    "description": row["description"].strip(),
                    "unit_price": float(row["unit_price"]),
                }
    except (FileNotFoundError, KeyError, ValueError):
        return {}
    return catalog


def calculate_totals(items: list, discount_rate: float = 0.0, tax_rate: float = 0.15) -> dict:
    """Calculate subtotal, discount amount, tax amount, and grand total."""
    if not 0.0 <= discount_rate <= 1.0:
        raise ValueError("Discount rate must be between 0.0 and 1.0")
    if tax_rate < 0.0:
        raise ValueError("Tax rate cannot be negative")

    subtotal = sum(item["unit_price"] * item["quantity"] for item in items)
    discount_amount = round(subtotal * discount_rate, 2)
    taxable_base = round(subtotal - discount_amount, 2)
    tax_amount = round(taxable_base * tax_rate, 2)
    total = round(taxable_base + tax_amount, 2)

    return {
        "subtotal": round(subtotal, 2),
        "discount": discount_amount,
        "tax": tax_amount,
        "total": total,
    }


def generate_quote_id(client_name: str, quote_date: str | None = None) -> str:
    """Generate a standardized quote ID: QT-YYYYMMDD-INITIALS."""
    clean_words = re.sub(r"[^A-Za-z0-9\s]", "", client_name).upper().split()
    initials = "".join(word[0] for word in clean_words[:3]) if clean_words else "CLI"
    date_part = (quote_date or date.today().isoformat()).replace("-", "")
    return f"QT-{date_part}-{initials}"


def export_pdf(quote_data: dict, filename: str = "quote.pdf") -> str:
    """Render the quote details and itemized table into a formatted A4 PDF."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()

    # Header
    pdf.set_font("helvetica", "B", 18)
    pdf.cell(0, 12, "TECHNICAL SERVICES QUOTATION", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(4)

    # Metadata
    pdf.set_font("helvetica", "", 11)
    pdf.cell(0, 7, f"Quote ID: {quote_data['quote_id']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Date: {quote_data['date']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Client: {quote_data['client_name']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # Table Header
    pdf.set_font("helvetica", "B", 10)
    pdf.set_fill_color(230, 230, 230)
    pdf.cell(25, 8, "Code", border=1, fill=True)
    pdf.cell(95, 8, "Description", border=1, fill=True)
    pdf.cell(20, 8, "Qty", border=1, align="C", fill=True)
    pdf.cell(25, 8, "Unit ($)", border=1, align="R", fill=True)
    pdf.cell(25, 8, "Total ($)", border=1, align="R", fill=True, new_x="LMARGIN", new_y="NEXT")

    # Table Rows
    pdf.set_font("helvetica", "", 10)
    for item in quote_data["items"]:
        line_total = item["unit_price"] * item["quantity"]
        pdf.cell(25, 8, item["code"], border=1)
        pdf.cell(95, 8, item["description"][:45], border=1)
        pdf.cell(20, 8, str(item["quantity"]), border=1, align="C")
        pdf.cell(25, 8, f"{item['unit_price']:.2f}", border=1, align="R")
        pdf.cell(25, 8, f"{line_total:.2f}", border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)

    # Totals Summary
    totals = quote_data["totals"]
    pdf.set_font("helvetica", "", 11)
    pdf.cell(165, 7, "Subtotal:", align="R")
    pdf.cell(25, 7, f"${totals['subtotal']:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(165, 7, "Discount:", align="R")
    pdf.cell(25, 7, f"-${totals['discount']:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(165, 7, "VAT (15%):", align="R")
    pdf.cell(25, 7, f"${totals['tax']:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("helvetica", "B", 12)
    pdf.cell(165, 9, "TOTAL:", align="R")
    pdf.cell(25, 9, f"${totals['total']:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.output(filename)
    return filename


if __name__ == "__main__":
    main()
