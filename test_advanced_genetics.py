"""
Unit tests for advanced_genetics.py (pytest).

Four methods are tested thoroughly, one test class each, so each class can be
run on its own:

    pytest test_advanced_genetics.py -v -k TestDeterminePhenotype
    pytest test_advanced_genetics.py -v -k TestGenerateWeightedGametes
    pytest test_advanced_genetics.py -v -k TestCalculateCrossWeighted
    pytest test_advanced_genetics.py -v -k TestCalculatePhenotypeFrequencies

Extra classes (apply_regulation and the GUI helpers) are at the bottom for redundancy.
Test names follow test_<unit>_<situation>_<expected result>.
"""

import time

import pytest

from advanced_genetics import (
    MAX_GENES,
    NOT_EXPRESSED,
    apply_regulation,
    build_phenotype_rows,
    calculate_cross_weighted,
    calculate_phenotype_frequencies,
    determine_phenotype,
    format_phenotype_label,
    generate_weighted_gametes,
    recombination_from_percent,
)
from genetics import calculate_cross

# Generous limit so a slow computer doesn't cause a false failure, but an
# infinite loop or runaway algorithm still fails the test.
TIME_LIMIT_SECONDS = 2


def assert_probabilities_equal(actual, expected, message=""):
    """Compare two {outcome: probability} dictionaries, allowing for float error."""
    assert set(actual) == set(expected), f"outcome keys differ. {message}"
    for outcome, probability in expected.items():
        assert actual[outcome] == pytest.approx(probability), (
            f"probability of {outcome}. {message}"
        )


# ===========================================================================
# determine_phenotype
# ===========================================================================

class TestDeterminePhenotype:

    @pytest.mark.parametrize("genotype, expected", [
        ("AA", "Dominant"),
        ("Aa", "Dominant"),
        ("aa", "Recessive"),
    ])
    def test_determinePhenotype_completeDominance_matchesExpected(self, genotype, expected):
        actual = determine_phenotype(genotype, "complete")
        assert actual == expected, f"complete dominance, genotype {genotype}"

    @pytest.mark.parametrize("genotype, expected", [
        ("AA", "Dominant"),
        ("Aa", "Intermediate"),
        ("aa", "Recessive"),
    ])
    def test_determinePhenotype_incompleteDominance_matchesExpected(self, genotype, expected):
        actual = determine_phenotype(genotype, "incomplete")
        assert actual == expected, f"incomplete dominance, genotype {genotype}"

    @pytest.mark.parametrize("genotype, expected", [
        ("AA", "Dominant"),
        ("Aa", "Both"),
        ("aa", "Recessive"),
    ])
    def test_determinePhenotype_codominance_matchesExpected(self, genotype, expected):
        actual = determine_phenotype(genotype, "codominant")
        assert actual == expected, f"codominance, genotype {genotype}"

    def test_determinePhenotype_noModelGiven_defaultsToCompleteDominance(self):
        actual = determine_phenotype("Aa")
        assert actual == "Dominant", "default model should be complete dominance"

    def test_determinePhenotype_lowercaseFirstHeterozygote_treatedAsHeterozygote(self):
        actual = determine_phenotype("aA", "incomplete")
        assert actual == "Intermediate", "'aA' should be normalized to 'Aa'"

    def test_determinePhenotype_otherGeneLetter_sameResultAsGeneA(self):
        actual = determine_phenotype("Bb", "codominant")
        assert actual == "Both", "gene letter should not change the phenotype"

    def test_determinePhenotype_unsupportedModel_raisesValueError(self):
        with pytest.raises(ValueError, match="Unsupported inheritance model"):
            determine_phenotype("Aa", "epistasis")

    @pytest.mark.parametrize("bad_genotype", ["A", "AB", "A1", "AAA", "", "A a"])
    def test_determinePhenotype_invalidGenotype_raisesValueError(self, bad_genotype):
        with pytest.raises(ValueError):
            determine_phenotype(bad_genotype)

    def test_determinePhenotype_numberInsteadOfString_raisesValueError(self):
        with pytest.raises(ValueError):
            determine_phenotype(12)


# ===========================================================================
# generate_weighted_gametes
# ===========================================================================

class TestGenerateWeightedGametes:

    def test_gametes_singleHeterozygousGene_splitsEvenly(self):
        actual = generate_weighted_gametes(["Aa"])
        assert_probabilities_equal(actual, {"A": 0.5, "a": 0.5})

    def test_gametes_singleHomozygousGene_oneGameteWithProbabilityOne(self):
        actual = generate_weighted_gametes(["AA"])
        assert_probabilities_equal(actual, {"A": 1.0})

    def test_gametes_noRecombinationGiven_allFourGametesEqual(self):
        actual = generate_weighted_gametes(["Aa", "Bb"])
        expected = {"AB": 0.25, "Ab": 0.25, "aB": 0.25, "ab": 0.25}
        assert_probabilities_equal(actual, expected, "independent assortment")

    def test_gametes_recombinationHalf_sameAsIndependent(self):
        actual = generate_weighted_gametes(["Aa", "Bb"], [0.5])
        expected = generate_weighted_gametes(["Aa", "Bb"])
        assert_probabilities_equal(actual, expected, "r=0.5 vs r omitted")

    def test_gametes_homozygousSecondGene_duplicateGametesMerged(self):
        actual = generate_weighted_gametes(["Aa", "BB"])
        assert_probabilities_equal(actual, {"AB": 0.5, "aB": 0.5})

    def test_gametes_couplingPhaseWithTenPercentRecombination_parentalGametesMostLikely(self):
        # "Aa","Bb" means chromosome 1 = A B, chromosome 2 = a b
        actual = generate_weighted_gametes(["Aa", "Bb"], [0.1])
        expected = {"AB": 0.45, "ab": 0.45, "Ab": 0.05, "aB": 0.05}
        assert_probabilities_equal(actual, expected, "coupling, r=0.1")

    def test_gametes_repulsionPhaseWithTenPercentRecombination_parentalGametesMostLikely(self):
        # "Aa","bB" means chromosome 1 = A b, chromosome 2 = a B
        actual = generate_weighted_gametes(["Aa", "bB"], [0.1])
        expected = {"Ab": 0.45, "aB": 0.45, "AB": 0.05, "ab": 0.05}
        assert_probabilities_equal(actual, expected, "repulsion, r=0.1")

    def test_gametes_completeLinkage_onlyParentalGametes(self):
        actual = generate_weighted_gametes(["Aa", "Bb"], [0.0])
        assert_probabilities_equal(actual, {"AB": 0.5, "ab": 0.5}, "r=0")

    def test_gametes_threeGenesWithDifferentDistances_probabilityIsProductOfStays(self):
        actual = generate_weighted_gametes(["Aa", "Bb", "Cc"], [0.1, 0.2])
        expected_ABC = 0.5 * (1 - 0.1) * (1 - 0.2)
        assert actual["ABC"] == pytest.approx(expected_ABC), "ABC has no crossovers"

    @pytest.mark.parametrize("recomb", [[0.0], [0.1], [0.25], [0.5]])
    def test_gametes_anyValidRecombination_probabilitiesSumToOne(self, recomb):
        actual = generate_weighted_gametes(["Aa", "Bb"], recomb)
        assert sum(actual.values()) == pytest.approx(1.0), f"recomb {recomb}"

    def test_gametes_fiveHeterozygousGenes_thirtyTwoGametes(self):
        actual = generate_weighted_gametes(["Aa", "Bb", "Cc", "Dd", "Ee"])
        assert len(actual) == 32, "2^5 distinct gametes"

    def test_gametes_inputListIsNotModified(self):
        genotypes = ["aA", "Bb"]
        generate_weighted_gametes(genotypes, [0.1])
        assert genotypes == ["aA", "Bb"], "input must keep its order and case"

    def test_gametes_sameInputTwice_sameResult(self):
        first = generate_weighted_gametes(["Aa", "Bb"], [0.2])
        second = generate_weighted_gametes(["Aa", "Bb"], [0.2])
        assert first == second, "results must be repeatable"

    def test_gametes_emptyList_raisesValueError(self):
        with pytest.raises(ValueError, match="At least one gene"):
            generate_weighted_gametes([])

    def test_gametes_invalidGenotype_raisesValueError(self):
        with pytest.raises(ValueError, match="Invalid genotype"):
            generate_weighted_gametes(["Aa", "B"])

    @pytest.mark.parametrize("recomb", [[], [0.1, 0.1]])
    def test_gametes_wrongNumberOfRecombinationValues_raisesValueError(self, recomb):
        with pytest.raises(ValueError, match="one recombination value"):
            generate_weighted_gametes(["Aa", "Bb"], recomb)

    @pytest.mark.parametrize("bad_value", [-0.01, 0.51, 1.0])
    def test_gametes_recombinationOutOfRange_raisesValueError(self, bad_value):
        with pytest.raises(ValueError, match="between 0 and 0.5"):
            generate_weighted_gametes(["Aa", "Bb"], [bad_value])


# ===========================================================================
# calculate_cross_weighted
# ===========================================================================

class TestCalculateCrossWeighted:

    def test_cross_AaTimesAa_gives121Ratio(self):
        actual = calculate_cross_weighted(["Aa"], ["Aa"])
        expected = {("AA",): 0.25, ("Aa",): 0.5, ("aa",): 0.25}
        assert_probabilities_equal(actual, expected)

    def test_cross_AATimesaa_allOffspringAa(self):
        actual = calculate_cross_weighted(["AA"], ["aa"])
        assert_probabilities_equal(actual, {("Aa",): 1.0})

    def test_cross_dihybrid_AaBbTimesAaBb_hasNineGenotypes(self):
        actual = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        assert len(actual) == 9, "3 genotypes per gene, 2 genes"

    def test_cross_dihybrid_AaBbTimesAaBb_doubleHeterozygoteIsFourSixteenths(self):
        actual = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        assert actual[("Aa", "Bb")] == pytest.approx(4 / 16)

    def test_cross_dihybrid_AaBbTimesAaBb_doubleHomozygousDominantIsOneSixteenth(self):
        actual = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        assert actual[("AA", "BB")] == pytest.approx(1 / 16)

    def test_cross_noRecombination_matchesOriginalCalculateCross(self):
        parent1, parent2 = ["Aa", "Bb"], ["Aa", "bb"]
        actual = calculate_cross_weighted(parent1, parent2)
        expected = calculate_cross(parent1, parent2)
        assert_probabilities_equal(actual, expected, "should match genetics.py")

    def test_cross_linkedParents_doubleRecessiveIsParentalGameteSquared(self):
        # aabb needs an "ab" gamete from each parent: 0.45 * 0.45
        actual = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.1])
        assert actual[("aa", "bb")] == pytest.approx(0.45 * 0.45)

    def test_cross_linkedParents_probabilitiesSumToOne(self):
        actual = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.1])
        assert sum(actual.values()) == pytest.approx(1.0)

    def test_cross_recomb2NotGiven_usesRecomb1ForBothParents(self):
        shared = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.1])
        explicit = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.1], [0.1])
        assert_probabilities_equal(shared, explicit)

    def test_cross_differentRecombinationPerParent_eachParentUsesOwnValue(self):
        # Parent 2 is completely linked, parent 1 is independent
        actual = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.5], [0.0])
        # aabb: parent 1 gives "ab" 0.25, parent 2 gives "ab" 0.5
        assert actual[("aa", "bb")] == pytest.approx(0.25 * 0.5)

    def test_cross_fiveGenes_allTwoHundredFortyThreeGenotypesSumToOne(self):
        five = ["Aa", "Bb", "Cc", "Dd", "Ee"]
        actual = calculate_cross_weighted(five, five)
        assert len(actual) == 3 ** 5, "3 genotypes per gene, 5 genes"
        assert sum(actual.values()) == pytest.approx(1.0)

    def test_cross_fiveGenes_finishesWithinTimeLimit(self):
        five = ["Aa", "Bb", "Cc", "Dd", "Ee"]
        start = time.perf_counter()
        calculate_cross_weighted(five, five, [0.1, 0.1, 0.1, 0.1])
        elapsed = time.perf_counter() - start
        assert elapsed < TIME_LIMIT_SECONDS, f"took {elapsed:.2f} seconds"

    def test_cross_sameInputTwice_sameResult(self):
        first = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.2])
        second = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.2])
        assert first == second, "results must be repeatable"

    def test_cross_moreThanMaxGenes_raisesValueError(self):
        six = ["Aa", "Bb", "Cc", "Dd", "Ee", "Ff"]
        assert len(six) == MAX_GENES + 1
        with pytest.raises(ValueError, match="between 1 and 5"):
            calculate_cross_weighted(six, six)

    @pytest.mark.parametrize("empty", [[], None])
    def test_cross_emptyParent_raisesValueError(self, empty):
        with pytest.raises(ValueError, match="at least one gene"):
            calculate_cross_weighted(empty, ["Aa"])

    def test_cross_differentGeneCounts_raisesValueError(self):
        with pytest.raises(ValueError, match="same number of genes"):
            calculate_cross_weighted(["Aa"], ["Aa", "Bb"])

    def test_cross_invalidGenotype_raisesValueError(self):
        with pytest.raises(ValueError, match="Invalid genotype"):
            calculate_cross_weighted(["A"], ["Aa"])

    def test_cross_differentGeneLettersAtSamePosition_raisesValueError(self):
        with pytest.raises(ValueError, match="same gene letter"):
            calculate_cross_weighted(["Aa"], ["Bb"])


# ===========================================================================
# calculate_phenotype_frequencies
# ===========================================================================

class TestCalculatePhenotypeFrequencies:

    def test_phenotypes_monohybridCompleteDominance_threeToOne(self):
        genotypes = calculate_cross_weighted(["Aa"], ["Aa"])
        actual = calculate_phenotype_frequencies(genotypes)
        expected = {("Dominant",): 0.75, ("Recessive",): 0.25}
        assert_probabilities_equal(actual, expected)

    def test_phenotypes_monohybridIncompleteDominance_oneTwoOne(self):
        genotypes = calculate_cross_weighted(["Aa"], ["Aa"])
        actual = calculate_phenotype_frequencies(genotypes, "incomplete")
        expected = {("Dominant",): 0.25, ("Intermediate",): 0.5, ("Recessive",): 0.25}
        assert_probabilities_equal(actual, expected)

    def test_phenotypes_monohybridCodominance_oneTwoOneWithBoth(self):
        genotypes = calculate_cross_weighted(["Aa"], ["Aa"])
        actual = calculate_phenotype_frequencies(genotypes, "codominant")
        expected = {("Dominant",): 0.25, ("Both",): 0.5, ("Recessive",): 0.25}
        assert_probabilities_equal(actual, expected)

    def test_phenotypes_dihybridCompleteDominance_nineThreeThreeOne(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        actual = calculate_phenotype_frequencies(genotypes)
        expected = {
            ("Dominant", "Dominant"): 9 / 16,
            ("Dominant", "Recessive"): 3 / 16,
            ("Recessive", "Dominant"): 3 / 16,
            ("Recessive", "Recessive"): 1 / 16,
        }
        assert_probabilities_equal(actual, expected)

    def test_phenotypes_dihybrid_probabilitiesSumToOneNotTwo(self):
        # Regression test for the old per-gene bug that summed to 200%
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        actual = calculate_phenotype_frequencies(genotypes)
        assert sum(actual.values()) == pytest.approx(1.0)

    def test_phenotypes_perGeneModels_eachGeneUsesOwnModel(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        actual = calculate_phenotype_frequencies(genotypes, ["incomplete", "complete"])
        # Gene A heterozygous (1/2) and gene B dominant (3/4)
        assert actual[("Intermediate", "Dominant")] == pytest.approx(0.5 * 0.75)

    def test_phenotypes_linkedCross_stillSumsToOne(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"], [0.1])
        actual = calculate_phenotype_frequencies(genotypes)
        assert sum(actual.values()) == pytest.approx(1.0)

    def test_phenotypes_activatesRegulation_recessiveFirstGeneSwitchesSecondOff(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        actual = calculate_phenotype_frequencies(genotypes, regulation=[None, "activates"])
        assert actual[("Recessive", NOT_EXPRESSED)] == pytest.approx(0.25)

    def test_phenotypes_inhibitsRegulation_dominantFirstGeneSwitchesSecondOff(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        actual = calculate_phenotype_frequencies(genotypes, regulation=[None, "inhibits"])
        assert actual[("Dominant", NOT_EXPRESSED)] == pytest.approx(0.75)

    def test_phenotypes_emptyInput_returnsEmptyDictionary(self):
        actual = calculate_phenotype_frequencies({})
        assert actual == {}

    def test_phenotypes_wrongNumberOfModels_raisesValueError(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        with pytest.raises(ValueError, match="one inheritance model per gene"):
            calculate_phenotype_frequencies(genotypes, ["complete"])

    def test_phenotypes_unsupportedModel_raisesValueError(self):
        genotypes = calculate_cross_weighted(["Aa"], ["Aa"])
        with pytest.raises(ValueError, match="Unsupported inheritance model"):
            calculate_phenotype_frequencies(genotypes, "epistasis")

    def test_phenotypes_unsupportedRegulation_raisesValueError(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        with pytest.raises(ValueError, match="Unsupported regulation type"):
            calculate_phenotype_frequencies(genotypes, regulation=[None, "blocks"])

    def test_phenotypes_sameInputTwice_sameResult(self):
        genotypes = calculate_cross_weighted(["Aa", "Bb"], ["Aa", "Bb"])
        first = calculate_phenotype_frequencies(genotypes)
        second = calculate_phenotype_frequencies(genotypes)
        assert first == second, "results must be repeatable"


# ===========================================================================
# apply_regulation
# ===========================================================================

class TestApplyRegulation:

    @pytest.mark.parametrize("genotypes, regulation, expected", [
        (("Aa", "Bb"), [None, "activates"], ["Dominant", "Dominant"]),
        (("aa", "Bb"), [None, "activates"], ["Recessive", NOT_EXPRESSED]),
        (("Aa", "Bb"), [None, "inhibits"], ["Dominant", NOT_EXPRESSED]),
        (("aa", "Bb"), [None, "inhibits"], ["Recessive", "Dominant"]),
        (("aa", "Bb"), [None, None], ["Recessive", "Dominant"]),
    ])
    def test_regulation_secondGene_matchesExpected(self, genotypes, regulation, expected):
        starting = ["Dominant" if any(c.isupper() for c in g) else "Recessive"
                    for g in genotypes]
        actual = apply_regulation(genotypes, starting, regulation)
        assert actual == expected, f"{genotypes} with {regulation}"

    def test_regulation_none_leavesPhenotypesUnchanged(self):
        actual = apply_regulation(("aa", "bb"), ["Recessive", "Recessive"], None)
        assert actual == ["Recessive", "Recessive"]

    def test_regulation_originalListIsNotModified(self):
        phenotypes = ["Recessive", "Dominant"]
        apply_regulation(("aa", "Bb"), phenotypes, [None, "activates"])
        assert phenotypes == ["Recessive", "Dominant"]

    def test_regulation_firstGeneRegulated_raisesValueError(self):
        with pytest.raises(ValueError, match="first gene"):
            apply_regulation(("Aa", "Bb"), ["Dominant", "Dominant"], ["activates", None])

    def test_regulation_wrongLength_raisesValueError(self):
        with pytest.raises(ValueError, match="one regulation entry per gene"):
            apply_regulation(("Aa", "Bb"), ["Dominant", "Dominant"], [None])


# ===========================================================================
# GUI helpers
# ===========================================================================

class TestGuiHelpers:

    def test_recombinationFromPercent_threeGenes_convertsFirstTwoToFractions(self):
        actual = recombination_from_percent([10, 20, 30], 3)
        assert actual == [pytest.approx(0.1), pytest.approx(0.2)], "last box unused"

    def test_recombinationFromPercent_oneGene_returnsNone(self):
        assert recombination_from_percent([50], 1) is None

    def test_recombinationFromPercent_tooFewValues_raisesValueError(self):
        with pytest.raises(ValueError):
            recombination_from_percent([10], 3)

    def test_formatPhenotypeLabel_twoGenes_matchesGuiFormat(self):
        actual = format_phenotype_label(("Aa", "bb"), ("Dominant", "Recessive"))
        assert actual == "A dominant, B recessive"

    def test_buildPhenotypeRows_guiScreenshotCross_twoRowsAtFiftyPercent(self):
        # Parent 1: Aa, bb    Parent 2: aa, BB
        freqs = calculate_cross_weighted(["Aa", "bb"], ["aa", "BB"])
        actual = build_phenotype_rows(freqs)
        labels = {row["phenotype"] for row in actual}
        assert labels == {"A dominant, B dominant", "A recessive, B dominant"}
        assert all(row["percent"] == "50.00" for row in actual)

    def test_buildPhenotypeRows_monohybrid_mostFrequentFirst(self):
        actual = build_phenotype_rows(calculate_cross_weighted(["Aa"], ["Aa"]))
        assert actual == [
            {"phenotype": "A dominant", "percent": "75.00"},
            {"phenotype": "A recessive", "percent": "25.00"},
        ]
