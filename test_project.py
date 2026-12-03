import pytest
from project import load_catalog, calculate_totals, generate_quote_id, export_pdf


def test_load_catalog(tmp_path):
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text("code,description,unit_price\nCAM-01,Test Camera,50.00\n", encoding="utf-8")

    result = load_catalog(str(csv_file))
    assert "CAM-01" in result
    assert result["CAM-01"]["description"] == "Test Camera"
    assert result["CAM-01"]["unit_price"] == 50.00
    assert load_catalog("non_existent.csv") == {}


def test_calculate_totals():
    items = [
        {"code": "CAM-01", "description": "Camera", "unit_price": 100.0, "quantity": 2},
        {"code": "INS-02", "description": "Install", "unit_price": 50.0, "quantity": 1},
    ]
    totals = calculate_totals(items, discount_rate=0.10, tax_rate=0.15)
    assert totals["subtotal"] == 250.00
    assert totals["discount"] == 25.00
    assert totals["tax"] == 33.75
    assert totals["total"] == 258.75

    with pytest.raises(ValueError):
        calculate_totals(items, discount_rate=1.5)


def test_generate_quote_id():
    assert generate_quote_id("Byron Carvajal", "2026-12-03") == "QT-20261203-BC"
    assert generate_quote_id("Alarmec Seguridad Integral", "2026-12-03") == "QT-20261203-ASI"
    assert generate_quote_id("   ", "2026-12-03") == "QT-20261203-CLI"


def test_export_pdf(tmp_path):
    output_path = tmp_path / "test_quote.pdf"
    sample_data = {
        "quote_id": "QT-20261203-BC",
        "client_name": "Byron Carvajal",
        "date": "2026-12-03",
        "items": [{"code": "CAM-01", "description": "Camera", "unit_price": 45.0, "quantity": 2}],
        "totals": {"subtotal": 90.0, "discount": 0.0, "tax": 13.5, "total": 103.5},
    }
    created = export_pdf(sample_data, filename=str(output_path))
    assert output_path.exists()
    assert created == str(output_path)
