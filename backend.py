"""
This file contains the mappings and logic for GUI buttons, features, and output. 
"""

import csv

from PySide6.QtCore import QObject, QUrl, Signal, Slot

import genetics

import advanced_genetics

# Number of offspring used for the Count column when gametes are not equally
# likely (linked genes), since "x of N Punnett boxes" no longer applies.
LINKED_COUNT_BASIS = 1000


def _pick(values, index, default):
    """Return values[index], or default if the list is missing or too short."""
    if values is not None and index < len(values):
        return values[index]
    return default


def _gametes_are_even(gametes):
    """True when every gamete has the same probability (Punnett-square case)."""
    probs = list(gametes.values())
    return max(probs) - min(probs) < 1e-9

"""
Display input to user for easy reference and confirmation.
Input: Parent input strings from GeneInputGroupv2 (ex. "" -> none, a -> one allele, aa -> two allele)
Output: genotype_rows, phenotype_rows
"""
def build_results(parent1_inputs, parent2_inputs, gene_names,
                  models=None, regulation=None, recomb1=None, recomb2=None):
    p1, p2 = [], []
    kept_models, kept_regulation = [], []
    kept_recomb1, kept_recomb2 = [], []

    for i, (name, g1, g2) in enumerate(zip(gene_names, parent1_inputs, parent2_inputs)):
        if not g1 and not g2:
            continue #empty gene slots
        if len(g1) != 2 or len(g2) != 2:
            raise ValueError(f"Gene {name}: Select both alleles for both parents.")
        p1.append(g1)
        p2.append(g2)

        # Settings are collected per slot, so keep only the slots that are used
        kept_models.append(_pick(models, i, "complete"))
        reg = _pick(regulation, i, "none")
        kept_regulation.append(None if reg in ("none", "", None) else reg)
        kept_recomb1.append(_pick(recomb1, i, 50))
        kept_recomb2.append(_pick(recomb2, i, 50))

    if not p1:
        raise ValueError("Select alleles for at least one gene.")

    # The first gene in the cross has no gene before it to be regulated by
    kept_regulation[0] = None

    # GUI percentages (0-50) -> fractions; the last gene's box is not used
    rec1 = advanced_genetics.recombination_from_percent(kept_recomb1, len(p1))
    rec2 = advanced_genetics.recombination_from_percent(kept_recomb2, len(p2))

    #Genetics logic mapping (genotypes stay in the order entered so linkage is correct)
    genotype_freqs = advanced_genetics.calculate_cross_weighted(p1, p2, rec1, rec2)

    #Count column: Punnett box count when gametes are equally likely,
    #otherwise expected count out of LINKED_COUNT_BASIS offspring
    gametes1 = advanced_genetics.generate_weighted_gametes(p1, rec1)
    gametes2 = advanced_genetics.generate_weighted_gametes(p2, rec2)
    if _gametes_are_even(gametes1) and _gametes_are_even(gametes2):
        total_boxes = len(gametes1) * len(gametes2)
    else:
        total_boxes = LINKED_COUNT_BASIS

    #Build result list with genotype, percent, and count via squares
    genotype_rows = [
        {
            "genotype": "".join(genotype),
            "percent": f"{freq * 100:.2f}",
            "count": f"{round(freq * total_boxes)} of {total_boxes}",
        }
        for genotype, freq in genotype_freqs.items()
    ]

    #Phenotypes use the chosen inheritance model per gene and any regulation
    phenotype_rows = advanced_genetics.build_phenotype_rows(
        genotype_freqs, kept_models, kept_regulation
    )

    return genotype_rows, phenotype_rows

"""
Write the most recent results to a .csv file: a genotype section followed by a
phenotype section, separated by a blank line.
"""
def write_results_csv(path, genotype_rows, phenotype_rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Genotype", "Frequency (%)", "Count (Expected)"])
        for row in genotype_rows:
            writer.writerow([row["genotype"], row["percent"], row["count"]])
        writer.writerow([])
        writer.writerow(["Phenotype", "Frequency (%)"])
        for row in phenotype_rows:
            writer.writerow([row["phenotype"], row["percent"]])


#GUI output formatting and potential errors
class CrossBackend(QObject):
    resultsReady = Signal(list, list, arguments=["genotypeRows", "phenotypeRows"])
    errorOccurred = Signal(str, arguments=["message"])
    exportFinished = Signal(str, arguments=["path"])

    def __init__(self, parent=None):
        super().__init__(parent)
        # Last successful calculation, so Export to CSV has something to write
        self._genotype_rows = []
        self._phenotype_rows = []

    @Slot(list, list, list, list, list, list, list)
    def calculate(self, parent1_inputs, parent2_inputs, gene_names,
                  models, regulation, recomb1, recomb2):
        try:
            genotype_rows, phenotype_rows = build_results(
                [str(g) for g in parent1_inputs],
                [str(g) for g in parent2_inputs],
                [str(n) for n in gene_names],
                [str(m) for m in models],
                [str(r) for r in regulation],
                [float(v) for v in recomb1],
                [float(v) for v in recomb2],
            )
        except ValueError as e:
            self.errorOccurred.emit(str(e))
            return
        self._genotype_rows = genotype_rows
        self._phenotype_rows = phenotype_rows
        self.resultsReady.emit(genotype_rows, phenotype_rows)

    # Called by the Clear button so a stale result can't be exported afterwards
    @Slot()
    def clear(self):
        self._genotype_rows = []
        self._phenotype_rows = []

    # Called by Export to CSV button path is whatever the file dialog returned
    @Slot(str)
    def exportCsv(self, path):
        if not self._genotype_rows:
            self.errorOccurred.emit("Nothing to export yet. Run Calculate Cross first.")
            return
        if path.startswith("file:"):
            path = QUrl(path).toLocalFile()   # "file:///C:/x.csv" -> "C:/x.csv"
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            write_results_csv(path, self._genotype_rows, self._phenotype_rows)
        except OSError as e:
            self.errorOccurred.emit(f"Could not save file: {e}")
            return
        self.exportFinished.emit(path)