"""
Unit tests for advanced_genetics.py (pytest)

One test class per method so each class can be run alone:

    pytest test_advanced_genetics_brady.py -v -k TestApplyRegulation
    pytest test_advanced_genetics_brady.py -v -k TestBuildPhenotypeRows
    pytest test_advanced_genetics_brady.py -v -k TestRecombinationFromPercent
    pytest test_advanced_genetics_brady.py -v -k TestFormatPhenotypeLabel


"""

import itertools
import time

import pytest

from advanced_genetics import (
    NOT_EXPRESSED,
    apply_regulation,
    build_phenotype_rows,
    format_phenotype_label,
    recombination_from_percent,
)


TIME_LIMIT_SECONDS = 2

def het_cross_freqs(letters):
    per_gene = []
    for letter in letters:
        upper, lower = letter.upper(), letter.lower()
        per_gene.append([
            (upper + upper, 0.25),
            (upper + lower, 0.50),
            (lower + lower, 0.25),
        ])

    freqs = {}
    for combo in itertools.product(*per_gene):
        genotypes = tuple(genotype for genotype, _ in combo)
        probability = 1.0
        for _, weight in combo:
            probability *= weight
        freqs[genotypes] = probability
    return freqs


def rows_as_dict(rows):
    return {row["phenotype"]: row["percent"] for row in rows}


# ===========================================================================
# apply_regulation
# ===========================================================================

class TestApplyRegulation:

    @pytest.mark.parametrize("genotypes, regulation, expected", [
        # gene 1 has a dominant allele
        (("AA", "Bb"), [None, "activates"], ["Dominant", "Dominant"]),
        (("Aa", "Bb"), [None, "activates"], ["Dominant", "Dominant"]),
        (("aA", "Bb"), [None, "activates"], ["Dominant", "Dominant"]),
        (("aa", "Bb"), [None, "activates"], ["Recessive", NOT_EXPRESSED]),


        # gene 1 has NO dominant allele
        (("AA", "Bb"), [None, "inhibits"], ["Dominant", NOT_EXPRESSED]),
        (("Aa", "Bb"), [None, "inhibits"], ["Dominant", NOT_EXPRESSED]),
        (("aa", "Bb"), [None, "inhibits"], ["Recessive", "Dominant"]),


        # no regulation on the second gene
        (("aa", "Bb"), [None, None], ["Recessive", "Dominant"]),
        (("AA", "Bb"), [None, None], ["Dominant", "Dominant"]),
    ])


    def test_applyRegulation_twoGenes_matchesExpected(self, genotypes, regulation, expected):
        starting = ["Dominant" if any(c.isupper() for c in g) else "Recessive"
                    for g in genotypes]
        actual = apply_regulation(genotypes, starting, regulation)
        assert actual == expected, f"{genotypes} with {regulation}"

    def test_applyRegulation_regulationIsNone_phenotypesUnchanged(self):
        actual = apply_regulation(("aa", "bb"), ["Recessive", "Recessive"], None)
        assert actual == ["Recessive", "Recessive"]

    def test_applyRegulation_allEntriesNone_phenotypesUnchanged(self):
        actual = apply_regulation(("aa", "Bb", "cc"), ["Recessive", "Dominant", "Recessive"],
                                  [None, None, None])
        assert actual == ["Recessive", "Dominant", "Recessive"]

    def test_applyRegulation_singleGene_phenotypeUnchanged(self):
        actual = apply_regulation(("Aa",), ["Dominant"], [None])
        assert actual == ["Dominant"]

    def test_applyRegulation_emptyInput_returnsEmptyList(self):
        assert apply_regulation((), [], None) == []

    def test_applyRegulation_regulatedGeneKeepsItsOwnLabelWhenExpressed(self):
        
        actual = apply_regulation(("Aa", "Bb"), ["Dominant", "Intermediate"],
                                  [None, "activates"])
        assert actual == ["Dominant", "Intermediate"]

    def test_applyRegulation_switchedOffGene_overridesAnyOtherLabel(self):
        actual = apply_regulation(("aa", "Bb"), ["Recessive", "Intermediate"],
                                  [None, "activates"])
        assert actual == ["Recessive", NOT_EXPRESSED]

    def test_applyRegulation_firstGeneLabelNeverChanges(self):
        actual = apply_regulation(("aa", "bb"), ["Recessive", "Recessive"],
                                  [None, "activates"])
        assert actual[0] == "Recessive"

    def test_applyRegulation_fourGenesMixedRules_eachGeneChecksOnlyThePreviousGene(self):
        genotypes = ("Aa", "bb", "Cc", "dd")
        starting = ["Dominant", "Recessive", "Dominant", "Recessive"]
        regulation = [None, "activates", "activates", "inhibits"]
        actual = apply_regulation(genotypes, starting, regulation)
        assert actual == ["Dominant", "Recessive", NOT_EXPRESSED, NOT_EXPRESSED]

    def test_applyRegulation_chain_usesPreviousGenotypeNotPreviousExpression(self):
        actual = apply_regulation(("aa", "Bb", "Cc"), ["Recessive", "Dominant", "Dominant"],
                                  [None, "activates", "activates"])
        assert actual == ["Recessive", NOT_EXPRESSED, "Dominant"]

    def test_applyRegulation_acceptsListAsGenotypes(self):
        actual = apply_regulation(["aa", "Bb"], ["Recessive", "Dominant"], [None, "activates"])
        assert actual == ["Recessive", NOT_EXPRESSED]

    def test_applyRegulation_returnsNewList(self):
        phenotypes = ["Recessive", "Dominant"]
        actual = apply_regulation(("aa", "Bb"), phenotypes, [None, "activates"])
        assert actual is not phenotypes, "must not return the same list object"

    def test_applyRegulation_inputPhenotypesNotModified(self):
        phenotypes = ["Recessive", "Dominant"]
        apply_regulation(("aa", "Bb"), phenotypes, [None, "activates"])
        assert phenotypes == ["Recessive", "Dominant"], "input list must be left alone"

    def test_applyRegulation_sameInputTwice_sameResult(self):
        first = apply_regulation(("aa", "Bb"), ["Recessive", "Dominant"], [None, "inhibits"])
        second = apply_regulation(("aa", "Bb"), ["Recessive", "Dominant"], [None, "inhibits"])
        assert first == second, "results must be repeatable"

    def test_applyRegulation_manyCalls_finishWithinTimeLimit(self):
        start = time.perf_counter()
        for _ in range(1000):
            apply_regulation(("Aa", "Bb", "Cc", "Dd", "Ee"),
                             ["Dominant"] * 5,
                             [None, "activates", "inhibits", "activates", "inhibits"])
        elapsed = time.perf_counter() - start
        assert elapsed < TIME_LIMIT_SECONDS, f"took {elapsed:.2f} seconds"

    def test_applyRegulation_firstGeneRegulated_raisesValueError(self):
        with pytest.raises(ValueError, match="first gene cannot be regulated"):
            apply_regulation(("Aa", "Bb"), ["Dominant", "Dominant"], ["activates", None])

    @pytest.mark.parametrize("regulation", [[None], [None, None, None]])
    def test_applyRegulation_wrongLength_raisesValueError(self, regulation):
        with pytest.raises(ValueError, match="one regulation entry per gene"):
            apply_regulation(("Aa", "Bb"), ["Dominant", "Dominant"], regulation)

    @pytest.mark.parametrize("bad_type", ["blocks", "ACTIVATES", "", 1])
    def test_applyRegulation_unsupportedType_raisesValueError(self, bad_type):
        with pytest.raises(ValueError, match="Unsupported regulation type"):
            apply_regulation(("Aa", "Bb"), ["Dominant", "Dominant"], [None, bad_type])


# ===========================================================================
# build_phenotype_rows
# ===========================================================================

class TestBuildPhenotypeRows:

    def test_rows_monohybridCompleteDominance_threeToOneRows(self):
        actual = build_phenotype_rows(het_cross_freqs("A"))
        assert actual == [
            {"phenotype": "A dominant", "percent": "75.00"},
            {"phenotype": "A recessive", "percent": "25.00"},
        ]

    def test_rows_incompleteDominance_intermediateRowIsFirst(self):
        actual = build_phenotype_rows(het_cross_freqs("A"), models="incomplete")
        assert actual[0] == {"phenotype": "A intermediate", "percent": "50.00"}
        assert rows_as_dict(actual) == {
            "A intermediate": "50.00",
            "A dominant": "25.00",
            "A recessive": "25.00",
        }

    def test_rows_codominance_usesBothLabel(self):
        actual = build_phenotype_rows(het_cross_freqs("A"), models="codominant")
        assert rows_as_dict(actual) == {
            "A both": "50.00",
            "A dominant": "25.00",
            "A recessive": "25.00",
        }

    def test_rows_modelsIsNone_sameAsCompleteDominance(self):
        freqs = het_cross_freqs("A")
        assert build_phenotype_rows(freqs, models=None) == build_phenotype_rows(freqs)

    def test_rows_dihybridCompleteDominance_nineThreeThreeOne(self):
        actual = build_phenotype_rows(het_cross_freqs("AB"))
        assert actual[0] == {"phenotype": "A dominant, B dominant", "percent": "56.25"}
        assert rows_as_dict(actual) == {
            "A dominant, B dominant": "56.25",
            "A dominant, B recessive": "18.75",
            "A recessive, B dominant": "18.75",
            "A recessive, B recessive": "6.25",
        }

    def test_rows_perGeneModels_eachGeneUsesItsOwnModel(self):
        actual = build_phenotype_rows(het_cross_freqs("AB"), models=["incomplete", "complete"])
        by_label = rows_as_dict(actual)
        assert len(actual) == 6, "3 phenotypes for gene A x 2 for gene B"
        assert by_label["A intermediate, B dominant"] == "37.50"
        assert by_label["A intermediate, B recessive"] == "12.50"

    def test_rows_activatesRegulation_geneBSwitchedOffWhenAIsRecessive(self):
        actual = build_phenotype_rows(het_cross_freqs("AB"), regulation=[None, "activates"])
        assert rows_as_dict(actual) == {
            "A dominant, B dominant": "56.25",
            "A dominant, B recessive": "18.75",
            "A recessive, B not expressed": "25.00",
        }

    def test_rows_inhibitsRegulation_geneBSwitchedOffWhenAIsDominant(self):
        actual = build_phenotype_rows(het_cross_freqs("AB"), regulation=[None, "inhibits"])
        assert actual[0] == {"phenotype": "A dominant, B not expressed", "percent": "75.00"}
        assert len(actual) == 3

    def test_rows_otherGeneLetters_labelsUseThoseLetters(self):
        actual = build_phenotype_rows(het_cross_freqs("DE"))
        assert "D dominant, E dominant" in rows_as_dict(actual)

    def test_rows_singleOutcome_oneRowAtOneHundredPercent(self):
        actual = build_phenotype_rows({("Aa",): 1.0})
        assert actual == [{"phenotype": "A dominant", "percent": "100.00"}]

    def test_rows_percentsAreRoundedToTwoDecimals(self):
        actual = build_phenotype_rows({("AA",): 1 / 3, ("aa",): 2 / 3})
        assert actual == [
            {"phenotype": "A recessive", "percent": "66.67"},
            {"phenotype": "A dominant", "percent": "33.33"},
        ]

    def test_rows_sortedMostFrequentFirst(self):
        actual = build_phenotype_rows(het_cross_freqs("ABC"))
        percents = [float(row["percent"]) for row in actual]
        assert percents == sorted(percents, reverse=True)

    def test_rows_percentsAddUpToOneHundred(self):
        actual = build_phenotype_rows(het_cross_freqs("ABC"), models="incomplete")
        total = sum(float(row["percent"]) for row in actual)
        assert total == pytest.approx(100.0, abs=0.005 * len(actual))

    def test_rows_everyRowHasExactlyTwoKeysAndStringPercent(self):
        for row in build_phenotype_rows(het_cross_freqs("AB")):
            assert set(row) == {"phenotype", "percent"}
            assert isinstance(row["percent"], str)
            assert len(row["percent"].split(".")[1]) == 2, "two decimal places"

    def test_rows_inputDictionaryNotModified(self):
        freqs = het_cross_freqs("AB")
        snapshot = dict(freqs)
        build_phenotype_rows(freqs, models="incomplete", regulation=[None, "activates"])
        assert freqs == snapshot, "input frequencies must be left alone"

    def test_rows_sameInputTwice_sameResult(self):
        freqs = het_cross_freqs("AB")
        assert build_phenotype_rows(freqs) == build_phenotype_rows(freqs)

    def test_rows_fiveGenes_finishesWithinTimeLimit(self):
        freqs = het_cross_freqs("ABCDE")      
        start = time.perf_counter()
        rows = build_phenotype_rows(freqs)
        elapsed = time.perf_counter() - start
        assert len(rows) == 32, "2 phenotypes per gene, 5 genes"
        assert elapsed < TIME_LIMIT_SECONDS, f"took {elapsed:.2f} seconds"

    def test_rows_unsupportedModel_raisesValueError(self):
        with pytest.raises(ValueError, match="Unsupported inheritance model"):
            build_phenotype_rows(het_cross_freqs("A"), models="epistasis")

    def test_rows_wrongNumberOfModels_raisesValueError(self):
        with pytest.raises(ValueError, match="one inheritance model per gene"):
            build_phenotype_rows(het_cross_freqs("AB"), models=["complete"])

    def test_rows_unsupportedRegulation_raisesValueError(self):
        with pytest.raises(ValueError, match="Unsupported regulation type"):
            build_phenotype_rows(het_cross_freqs("AB"), regulation=[None, "blocks"])

    def test_rows_firstGeneRegulated_raisesValueError(self):
        with pytest.raises(ValueError, match="first gene cannot be regulated"):
            build_phenotype_rows(het_cross_freqs("AB"), regulation=["activates", None])

    @pytest.mark.xfail(raises=StopIteration, reason=(
        "Known edge case: build_phenotype_rows({}) calls next(iter({})) and "
        "crashes instead of returning []. Remove this marker if the team fixes it."))
    def test_rows_emptyFrequencies_returnsEmptyList(self):
        assert build_phenotype_rows({}) == []


# ===========================================================================
# recombination_from_percent
# ===========================================================================

class TestRecombinationFromPercent:

    @pytest.mark.parametrize("percents, n_genes, expected", [
        ([10], 2, [0.10]),
        ([10, 20], 3, [0.10, 0.20]),
        ([1, 2, 3, 4], 5, [0.01, 0.02, 0.03, 0.04]),
        ([12.5], 2, [0.125]),
        ([0], 2, [0.0]),
        ([50], 2, [0.5]),
        ([50, 50], 3, [0.5, 0.5]),
    ])
    def test_recombinationFromPercent_validValues_convertedToFractions(
            self, percents, n_genes, expected):
        actual = recombination_from_percent(percents, n_genes)
        assert actual == pytest.approx(expected), f"{percents} for {n_genes} genes"

    @pytest.mark.parametrize("n_genes", [1, 0, -1])
    def test_recombinationFromPercent_oneGeneOrFewer_returnsNone(self, n_genes):
        assert recombination_from_percent([25], n_genes) is None

    def test_recombinationFromPercent_oneGeneEmptyList_returnsNone(self):
        assert recombination_from_percent([], 1) is None

    def test_recombinationFromPercent_lastGenesBoxIgnored(self):
        actual = recombination_from_percent([10, 20, 30], 3)
        assert actual == pytest.approx([0.1, 0.2])

    def test_recombinationFromPercent_extraValues_ignored(self):
        actual = recombination_from_percent([10, 99, 99, 99], 2)
        assert actual == pytest.approx([0.1])

    @pytest.mark.parametrize("n_genes", [2, 3, 4, 5])
    def test_recombinationFromPercent_resultLengthIsGenesMinusOne(self, n_genes):
        actual = recombination_from_percent([5] * 5, n_genes)
        assert len(actual) == n_genes - 1

    def test_recombinationFromPercent_stringValuesFromGui_converted(self):
        actual = recombination_from_percent(["10", "25"], 3)
        assert actual == pytest.approx([0.10, 0.25])

    def test_recombinationFromPercent_tupleInput_returnsList(self):
        actual = recombination_from_percent((10, 20), 3)
        assert isinstance(actual, list)
        assert actual == pytest.approx([0.1, 0.2])

    def test_recombinationFromPercent_resultsAreFloats(self):
        actual = recombination_from_percent([10, 20], 3)
        assert all(isinstance(value, float) for value in actual)

    def test_recombinationFromPercent_inputListNotModified(self):
        percents = [10, 20, 30]
        recombination_from_percent(percents, 3)
        assert percents == [10, 20, 30]

    def test_recombinationFromPercent_outOfRangeValue_convertedWithoutValidation(self):
        assert recombination_from_percent([80], 2) == pytest.approx([0.8])

    def test_recombinationFromPercent_sameInputTwice_sameResult(self):
        first = recombination_from_percent([10, 20], 3)
        second = recombination_from_percent([10, 20], 3)
        assert first == second, "results must be repeatable"

    @pytest.mark.parametrize("percents, n_genes", [
        ([], 2),
        ([10], 3),
        ([10, 20], 4),
    ])
    def test_recombinationFromPercent_tooFewValues_raisesValueError(self, percents, n_genes):
        with pytest.raises(ValueError, match="one recombination value"):
            recombination_from_percent(percents, n_genes)

    def test_recombinationFromPercent_nonNumericText_raisesValueError(self):
        with pytest.raises(ValueError):
            recombination_from_percent(["abc"], 2)

    def test_recombinationFromPercent_noneValue_raisesTypeError(self):
        with pytest.raises(TypeError):
            recombination_from_percent([None], 2)


# ===========================================================================
# format_phenotype_label
# ===========================================================================

class TestFormatPhenotypeLabel:

    def test_label_twoGenes_matchesGuiFormat(self):
        actual = format_phenotype_label(("Aa", "bb"), ("Dominant", "Recessive"))
        assert actual == "A dominant, B recessive"

    def test_label_singleGene_hasNoSeparator(self):
        actual = format_phenotype_label(("Aa",), ("Dominant",))
        assert actual == "A dominant"

    def test_label_threeGenes_joinedWithCommaAndSpace(self):
        actual = format_phenotype_label(("AA", "bb", "Cc"),
                                        ("Dominant", "Recessive", "Dominant"))
        assert actual == "A dominant, B recessive, C dominant"

    def test_label_fiveGenes_allGenesListedInOrder(self):
        genotypes = ("Aa", "Bb", "Cc", "Dd", "Ee")
        labels = ("Dominant", "Recessive", "Both", "Intermediate", NOT_EXPRESSED)
        actual = format_phenotype_label(genotypes, labels)
        assert actual == ("A dominant, B recessive, C both, "
                          "D intermediate, E not expressed")

    @pytest.mark.parametrize("label, expected", [
        ("Dominant", "A dominant"),
        ("Recessive", "A recessive"),
        ("Intermediate", "A intermediate"),
        ("Both", "A both"),
        (NOT_EXPRESSED, "A not expressed"),
    ])
    def test_label_everyPhenotypeLabel_isLowercased(self, label, expected):
        assert format_phenotype_label(("Aa",), (label,)) == expected

    def test_label_alreadyLowercaseOrUppercaseLabel_isLowercased(self):
        assert format_phenotype_label(("Aa",), ("DOMINANT",)) == "A dominant"

    @pytest.mark.parametrize("genotype, expected", [
        ("AA", "A dominant"),
        ("Aa", "A dominant"),
        ("aA", "A dominant"),
        ("aa", "A dominant"),
    ])
    def test_label_geneLetterAlwaysUppercase_whateverTheGenotypeCase(self, genotype, expected):
        assert format_phenotype_label((genotype,), ("Dominant",)) == expected

    @pytest.mark.parametrize("letter", ["B", "C", "E", "Z"])
    def test_label_otherGeneLetters_usedInLabel(self, letter):
        genotype = letter + letter.lower()
        assert format_phenotype_label((genotype,), ("Both",)) == f"{letter} both"

    def test_label_listsAcceptedInsteadOfTuples(self):
        actual = format_phenotype_label(["Aa", "bb"], ["Dominant", "Recessive"])
        assert actual == "A dominant, B recessive"

    def test_label_returnsString(self):
        assert isinstance(format_phenotype_label(("Aa",), ("Dominant",)), str)

    def test_label_emptyInput_returnsEmptyString(self):
        assert format_phenotype_label((), ()) == ""

    def test_label_sameInputTwice_sameResult(self):
        first = format_phenotype_label(("Aa", "bb"), ("Dominant", "Recessive"))
        second = format_phenotype_label(("Aa", "bb"), ("Dominant", "Recessive"))
        assert first == second, "results must be repeatable"
