

import csv
from backend import build_results, write_results_csv, CrossBackend


# Test 1: build_results()
def test_build_results():
    genotypes, phenotypes = build_results(["Aa"], ["Aa"], ["A"])

    assert genotypes == [
        {"genotype": "AA", "percent": "25.00", "count": "1 of 4"},
        {"genotype": "Aa", "percent": "50.00", "count": "2 of 4"},
        {"genotype": "aa", "percent": "25.00", "count": "1 of 4"},
    ]
    assert phenotypes == [
        {"phenotype": "A dominant", "percent": "75.00"},
        {"phenotype": "A recessive", "percent": "25.00"},
    ]


# Test 2: write_results_csv()
def test_write_results_csv(tmp_path):
    file = tmp_path / "results.csv"
    genotypes = [{"genotype": "Aa", "percent": "100.00", "count": "1 of 1"}]
    phenotypes = [{"phenotype": "A dominant", "percent": "100.00"}]

    write_results_csv(file, genotypes, phenotypes)

    with open(file) as f:
        rows = list(csv.reader(f))
    assert rows[0] == ["Genotype", "Frequency (%)", "Count (Expected)"]
    assert rows[1] == ["Aa", "100.00", "1 of 1"]
    assert rows[3] == ["Phenotype", "Frequency (%)"]
    assert rows[4] == ["A dominant", "100.00"]


# Test 3: CrossBackend.exportCsv()
def test_exportCsv(tmp_path):
    backend = CrossBackend()
    backend.calculate(["Aa"], ["Aa"], ["A"])

    backend.exportCsv(str(tmp_path / "results"))  # no .csv on purpose

    assert (tmp_path / "results.csv").exists()


# Test 4: CrossBackend.clear()
def test_clear(tmp_path):
    backend = CrossBackend()
    errors = []
    backend.errorOccurred.connect(errors.append)
    backend.calculate(["Aa"], ["Aa"], ["A"])

    backend.clear()
    backend.exportCsv(str(tmp_path / "results.csv"))

    assert errors == ["Nothing to export yet. Run Calculate Cross first."]
    assert not (tmp_path / "results.csv").exists()
