"""
Advanced inheritance features built on top of genetics.py.

genetics.py handles the basic case: complete dominance with independent
assortment. This file adds:
  - inheritance models (complete, incomplete, codominant)  -> FR6, FR10, FR12
  - a limit of 1-5 genes per cross                         -> FR3, NR4
  - weighted gametes / recombination (linkage)             -> FR13
  - regulation (one gene activating or inhibiting the next)
  - small helpers that match what the GUI sends and shows

This file does not modify genetics.py; it imports from it.
"""

from collections import Counter

from genetics import combine_gametes, normalize_genotype, validate_genotype

MAX_GENES = 5
INHERITANCE_MODELS = ("complete", "incomplete", "codominant")
REGULATION_TYPES = (None, "activates", "inhibits")

# Phenotype label used when regulation switches a gene's trait off
NOT_EXPRESSED = "Not expressed"


# ---------------------------------------------------------------------------
# Phenotypes
# ---------------------------------------------------------------------------

def determine_phenotype(genotype, model="complete"):
    """
    Determine the phenotype of one gene under the chosen inheritance model.

    Args:
        genotype: One gene's genotype, such as "AA", "Aa", or "aa".
        model: One of INHERITANCE_MODELS.

    Returns:
        "Dominant" or "Recessive" for homozygous genotypes (all models).
        For heterozygous genotypes the result depends on the model:
            complete   -> "Dominant"      (the dominant allele hides the other)
            incomplete -> "Intermediate"  (a blend of both traits)
            codominant -> "Both"          (both traits show at once)

    Raises ValueError for an invalid genotype or an unsupported model.
    """
    genotype = normalize_genotype(genotype)
    if model not in INHERITANCE_MODELS:
        raise ValueError(f"Unsupported inheritance model: {model}")

    if genotype.isupper():
        return "Dominant"
    if genotype.islower():
        return "Recessive"

    # Only heterozygous genotypes (like "Aa") reach this point
    if model == "incomplete":
        return "Intermediate"
    if model == "codominant":
        return "Both"
    return "Dominant"


def _expand_models(models, n_genes):
    """
    Turn the models argument into one model per gene.

    A single string (such as "incomplete") applies to every gene. A list
    lets each gene use its own model, such as ["incomplete", "complete"].
    None means complete dominance everywhere.
    """
    if models is None:
        models = "complete"
    if isinstance(models, str):
        return [models] * n_genes
    if len(models) != n_genes:
        raise ValueError("Provide one inheritance model per gene.")
    return list(models)


def _expand_regulation(regulation, n_genes):
    """
    Validate the regulation argument and return one entry per gene.

    regulation[i] describes how gene i is regulated by the gene before it.
    Each entry is None (no regulation), "activates", or "inhibits". The
    first gene has nothing before it, so its entry must be None.
    """
    if regulation is None:
        return [None] * n_genes
    if len(regulation) != n_genes:
        raise ValueError("Provide one regulation entry per gene.")
    if regulation[0] is not None:
        raise ValueError("The first gene cannot be regulated.")
    for entry in regulation:
        if entry not in REGULATION_TYPES:
            raise ValueError(f"Unsupported regulation type: {entry}")
    return list(regulation)


def apply_regulation(genotypes, phenotypes, regulation):
    """
    Adjust per-gene phenotypes for regulation between neighboring genes.

    Args:
        genotypes: Tuple of genotype strings for one offspring, one per gene.
        phenotypes: List of phenotype labels for that offspring, one per gene.
        regulation: List of None / "activates" / "inhibits", one per gene.

    Returns:
        A new list of phenotype labels.

    A gene is "active" when it has at least one dominant (uppercase) allele.
        "activates": the regulated gene is only expressed if the gene
                     before it is active.
        "inhibits":  the regulated gene is only expressed if the gene
                     before it is NOT active.
    A gene that is switched off gets the label NOT_EXPRESSED.

    This is based on the regulation arrows in the GUI and may need to change
    if the team defines regulation differently.
    """
    regulation = _expand_regulation(regulation, len(genotypes))
    result = list(phenotypes)

    for i in range(1, len(genotypes)):
        previous_active = any(c.isupper() for c in genotypes[i - 1])
        if regulation[i] == "activates" and not previous_active:
            result[i] = NOT_EXPRESSED
        elif regulation[i] == "inhibits" and previous_active:
            result[i] = NOT_EXPRESSED

    return result


def calculate_phenotype_frequencies(genotype_frequencies, models="complete",
                                    regulation=None):
    """
    Calculate phenotype probabilities from offspring genotype probabilities.

    Args:
        genotype_frequencies: Dictionary returned by calculate_cross() or
            calculate_cross_weighted().
        models: One inheritance model for all genes, or a list with one
            model per gene.
        regulation: Optional list of None / "activates" / "inhibits".

    Returns:
        A dictionary mapping a tuple of per-gene phenotypes, such as
        ("Dominant", "Recessive"), to its probability.

    Each genotype is converted to a phenotype tuple, and genotypes that
    give the same tuple have their probabilities added together. Keying on
    the whole tuple keeps different genes separate, so the results always
    add up to 1.
    """
    phenotypes = Counter()

    for genotypes, frequency in genotype_frequencies.items():
        per_gene_models = _expand_models(models, len(genotypes))
        labels = [
            determine_phenotype(genotype, model)
            for genotype, model in zip(genotypes, per_gene_models)
        ]
        labels = apply_regulation(genotypes, labels, regulation)
        phenotypes[tuple(labels)] += frequency

    return dict(phenotypes)


# ---------------------------------------------------------------------------
# Gametes and crosses with recombination (linkage)
# ---------------------------------------------------------------------------

def generate_weighted_gametes(genotypes, recomb=None):
    """
    Generate every possible gamete for one parent, with its probability.

    Args:
        genotypes: Genotype strings in the order entered, such as
            ["Aa", "Bb"]. The first character of each genotype is
            chromosome 1 (the GUI's "Allele 1" box) and the second is
            chromosome 2 ("Allele 2"). Do NOT normalize these first: the
            input order is what tells us which alleles sit together.
            "Aa","Bb" means AB/ab; "Aa","bB" means Ab/aB.
        recomb: Recombination frequency (0 to 0.5) between each pair of
            neighboring genes, so len(genotypes) - 1 values. recomb[0] is
            between genes 1 and 2, recomb[1] between genes 2 and 3, and so
            on. None means independent assortment (0.5 everywhere).

    Returns:
        A dictionary mapping each gamete string to its probability.

    A gamete is built left to right. It starts on either chromosome with
    equal chance, then at each following gene it stays on the same
    chromosome with probability (1 - r) or crosses over with probability r.
    This assumes no interference between crossovers. Gametes that come out
    identical (for example from homozygous genes) are merged.
    """
    n = len(genotypes)
    if n == 0:
        raise ValueError("At least one gene is required.")
    for genotype in genotypes:
        if not validate_genotype(genotype):
            raise ValueError(f"Invalid genotype: {genotype}")

    if recomb is None:
        recomb = [0.5] * (n - 1)
    if len(recomb) != n - 1:
        raise ValueError("Provide one recombination value per adjacent gene pair.")
    for r in recomb:
        if not 0 <= r <= 0.5:
            raise ValueError("Recombination frequency must be between 0 and 0.5.")

    probs = Counter()

    for start in (0, 1):
        # Each path is (alleles so far, current chromosome, probability)
        paths = [("", start, 0.5)]
        for i in range(n):
            new_paths = []
            for alleles, current, p in paths:
                if i == 0:
                    options = [(current, 1.0)]
                else:
                    r = recomb[i - 1]
                    # (stay on this chromosome, cross over to the other one)
                    options = [(current, 1 - r), (1 - current, r)]
                for chromosome, weight in options:
                    if weight > 0:
                        new_paths.append(
                            (alleles + genotypes[i][chromosome], chromosome, p * weight)
                        )
            paths = new_paths
        for alleles, _, p in paths:
            probs[alleles] += p

    return dict(probs)


def calculate_cross_weighted(parent1, parent2, recomb1=None, recomb2=None):
    """
    Calculate offspring genotype probabilities, with optional linkage.

    This does the same job as genetics.calculate_cross, but each gamete has
    its own probability instead of all gametes being equally likely. With
    no recombination values it gives the same answer as calculate_cross.

    Args:
        parent1: Raw genotype strings for the first parent (order matters).
        parent2: Raw genotype strings for the second parent.
        recomb1: Recombination frequencies (0 to 0.5) for parent 1.
        recomb2: Recombination frequencies for parent 2. Defaults to recomb1.

    Returns:
        A dictionary mapping each offspring genotype tuple to its
        probability (a decimal between 0 and 1), sorted by genotype.

    Raises ValueError for empty input, mismatched gene counts, a cross
    outside 1-MAX_GENES genes, invalid genotypes, or parents that use
    different gene letters at the same position.
    """
    if not parent1 or not parent2:
        raise ValueError("Both parents must have at least one gene.")
    if len(parent1) != len(parent2):
        raise ValueError("Both parents must have the same number of genes.")
    if not 1 <= len(parent1) <= MAX_GENES:
        raise ValueError(f"A cross must include between 1 and {MAX_GENES} genes.")

    for genotype1, genotype2 in zip(parent1, parent2):
        if not validate_genotype(genotype1) or not validate_genotype(genotype2):
            raise ValueError(f"Invalid genotype: {genotype1} / {genotype2}")
        if genotype1.upper() != genotype2.upper():
            raise ValueError("Both parents must use the same gene letter at each locus.")

    if recomb2 is None:
        recomb2 = recomb1

    gametes1 = generate_weighted_gametes(parent1, recomb1)
    gametes2 = generate_weighted_gametes(parent2, recomb2)

    outcomes = Counter()

    # Every gamete pairing contributes the product of the two probabilities
    for gamete1, p1 in gametes1.items():
        for gamete2, p2 in gametes2.items():
            outcomes[combine_gametes(gamete1, gamete2)] += p1 * p2

    return {genotype: p for genotype, p in sorted(outcomes.items())}


# ---------------------------------------------------------------------------
# GUI helpers
# ---------------------------------------------------------------------------

def recombination_from_percent(percent_values, n_genes):
    """
    Convert the GUI's Recombination boxes into values for the calculator.

    Args:
        percent_values: The spinbox values for the active genes, in order,
            as whole percentages (0 to 50).
        n_genes: How many genes are active in the cross.

    Returns:
        A list of n_genes - 1 fractions (0 to 0.5), or None for a
        single-gene cross.

    Each gene's box is read as the distance from that gene to the NEXT one,
    so the last gene's box is not used. The GUI currently defaults every box
    to 0, which means "completely linked"; the default should be 50 (fully
    independent) so an untouched cross behaves like a normal Punnett square.
    """
    if n_genes <= 1:
        return None
    if len(percent_values) < n_genes - 1:
        raise ValueError("Provide one recombination value per adjacent gene pair.")
    return [float(v) / 100 for v in percent_values[:n_genes - 1]]


def format_phenotype_label(genotypes, labels):
    """
    Build the text shown in the Phenotypic Outcomes table.

    Args:
        genotypes: Offspring genotype tuple, such as ("Aa", "bb"), used to
            get each gene's letter.
        labels: Per-gene phenotype labels, such as ("Dominant", "Recessive").

    Returns:
        A string such as "A dominant, B recessive", matching the format the
        GUI already displays.
    """
    return ", ".join(
        f"{genotype[0].upper()} {label.lower()}"
        for genotype, label in zip(genotypes, labels)
    )


def build_phenotype_rows(genotype_freqs, models="complete", regulation=None):
    """
    Build the rows for the Phenotypic Outcomes table.

    Args:
        genotype_freqs: Dictionary from calculate_cross_weighted().
        models, regulation: Same as calculate_phenotype_frequencies().

    Returns:
        A list of {"phenotype": text, "percent": "50.00"} dictionaries,
        most frequent first, in the same format backend.py already uses.
    """
    rows = []
    # Label text needs the gene letters, so take them from any one genotype
    example = next(iter(genotype_freqs))
    for labels, freq in calculate_phenotype_frequencies(
            genotype_freqs, models, regulation).items():
        rows.append((format_phenotype_label(example, labels), freq))

    rows.sort(key=lambda row: -row[1])
    return [
        {"phenotype": text, "percent": f"{freq * 100:.2f}"}
        for text, freq in rows
    ]