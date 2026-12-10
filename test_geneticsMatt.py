"""
Name: Matt Gagne
Team Project: Genetic Calculator
Tests: {
       calculate_cross,
       calculate_phenotype_frequencies,
       generate_gametes
       } within genetics.py
Framework: pytest

Tests are given extra descriptive names!
"""

import pytest
from genetics import (
    calculate_cross,
    calculate_phenotype_frequencies,
    generate_gametes,
    )
    
#Unit Tests for generate_gametes

def test_gametes_heterozygous_gene_gives_both_alleles():
    assert generate_gametes(["Aa"]) == ["A", "a"]
    
def test_gametes_two_heterozygous_genes_give_four_gametes():
    assert generate_gametes(["Aa", "Bb"]) == ["AB", "Ab", "aB", "ab"]
    
def test_gametes_three_heterozygous_genes_give_eight_gametes():
    assert generate_gametes(["Aa", "Bb", "Cc"]) == [
        "ABC", "ABc", "AbC", "Abc", "aBC", "aBc", "abC", "abc"
    ]

def test_gametes_homozygous_gene_has_no_duplicates():
    assert generate_gametes(["AA", "Bb"]) == ["AB", "Ab"]
    
def test_gametes_homozygous_gene_second_has_no_duplicates():
    assert generate_gametes(["Aa", "BB"]) == ["AB", "aB"]

def test_gametes_input_is_normalized_first():
    assert generate_gametes(["aA", "bB"]) == ["AB", "Ab", "aB", "ab"]

#Unit tests for calculate_cross

def test_cross_heterozygous_parents_give_1_2_1_ratio():
    result = calculate_cross(["Aa"], ["Aa"])

    assert result == pytest.approx({("AA",): 0.25, ("Aa",): 0.5, ("aa",): 0.25})


def test_cross_dominant_and_recessive_parents_give_all_heterozygous():
    result = calculate_cross(["AA"], ["aa"])

    assert result == pytest.approx({("Aa",): 1.0})

def test_cross_dihybrid_gives_nine_genotypes():
    result = calculate_cross(["Aa", "Bb"], ["Aa", "Bb"])

    assert len(result) == 9
    assert result[("Aa", "Bb")] == pytest.approx(4 / 16)
    assert result[("aa", "bb")] == pytest.approx(1 / 16)
    
def test_cross_trihybrid_shape():
    result = calculate_cross(["Aa", "bb", "Cc"], ["aa", "Bb", "Cc"])

    assert len(result) == 12
    assert result[("Aa", "Bb", "Cc")] == pytest.approx(1 / 8)
    assert result[("aa", "bb", "cc")] == pytest.approx(1 / 16)
    assert sum(result.values()) == pytest.approx(1.0)
    
def test_cross_probabilities_add_up_to_one():
    result = calculate_cross(["Aa", "bb", "Cc"], ["aa", "Bb", "Cc"])

    assert sum(result.values()) == pytest.approx(1.0)
    
@pytest.mark.parametrize(
    "parent1, parent2, message",
    [
        ([], ["Aa"], "at least one gene"),
        (["Aa", "Bb"], ["Aa"], "same number of genes"),
        (["A1"], ["Aa"], "Invalid genotype"),
        (["Aa"], ["A1"], "Invalid genotype"),
        (["Aa"], ["A"], "Invalid genotype"),
        (["Aa"], ["Bb"], "same gene letter"),
    ],
        ids=[
        "empty_parent",
        "gene_count_mismatch",
        "invalid_parent1",
        "invalid_parent2",
        "missing_allele_parent2",
        "gene_letter_mismatch",
    ],
)

def test_cross_bad_input_raises_value_error(parent1, parent2, message):
    with pytest.raises(ValueError, match=message):
        calculate_cross(parent1, parent2)
        
#Unit tests for phenotype_frequencies

def test_phenotypes_monohybrid_gives_3_to_1_ratio():
    genotypes = {("AA",): 0.25, ("Aa",): 0.5, ("aa",): 0.25}

    result = calculate_phenotype_frequencies(genotypes)

    assert result == pytest.approx({"Dominant": 0.75, "Recessive": 0.25})


def test_phenotypes_same_phenotype_frequencies_are_added():
    genotypes = {("AA",): 0.5, ("Aa",): 0.5}

    result = calculate_phenotype_frequencies(genotypes)

    assert result == pytest.approx({"Dominant": 1.0})


def test_phenotypes_empty_input_returns_empty_dict():
    assert calculate_phenotype_frequencies({}) == {}


def test_phenotypes_input_is_not_changed():
    genotypes = {("AA",): 0.25, ("Aa",): 0.5, ("aa",): 0.25}
    original = dict(genotypes)

    calculate_phenotype_frequencies(genotypes)

    assert genotypes == original
       