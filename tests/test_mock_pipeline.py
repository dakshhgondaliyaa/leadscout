import os
import csv
import subprocess
import sys

def test_mock_pipeline_csv_output(tmp_path):
    # Setup paths
    main_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
    output_csv = tmp_path / "results.csv"
    
    # Run CLI in mock mode
    result = subprocess.run([
        sys.executable, main_script,
        "--location", "Anywhere",
        "--radius", "1000",
        "--keyword", "software",
        "--output", str(output_csv),
        "--mock"
    ], capture_output=True, text=True)
    
    assert result.returncode == 0, f"CLI failed: {result.stderr}"
    assert "Found 4 places." in result.stdout
    
    # Verify CSV output
    assert output_csv.exists()
    
    with open(output_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        
        assert len(rows) == 4
        assert "Name" in reader.fieldnames
        assert "Category" in reader.fieldnames
        
        assert rows[0]["Name"] == "Python Software Foundation"
        assert rows[0]["Website"] == "https://www.python.org"
