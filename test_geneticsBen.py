'''
unit tests for genetics.py testing the functions:
    1. validate_genotype
    2. normalize_genotype
    3. combine_gametes
    4. determine_phenotype



'''

import pytest

from genetics import validate_genotype, normalize_genotype, combine_gametes, determine_phenotype

# testing validate_genotype

def test_validate_genotype_accepts_HZ_dom():
    assert validate_genotype("AA") is True, "AA should be a valid genotype"

def test_validate_genotype_accepts_heterozygous():
    assert validate_genotype("Aa") is True, "Aa should be a valid genotype"

def test_validate_genotype_accepts_HZ_rec():
    assert validate_genotype("aa") is True, "aa should be a valid genotype"

def test_validate_genotype_accepts_rev_order():
    assert validate_genotype("aA") is True, "aA is the same gene as Aa"



# testing normalize_genotype


def test_normalize_genotype_dominant_first():
    assert normalize_genotype("aA") == "Aa", "aA should become Aa"

def test_normalize_genotype_raises_on_mismatched_letters():
    with pytest.raises(ValueError):
        normalize_genotype("AB")

def test_normalize_genotype_raises_on_wrong_length():
    with pytest.raises(ValueError):
        normalize_genotype("A")
    with pytest.raises(ValueError):
        normalize_genotype("")


# testing combine_gametes


def test_combine_gametes_two_genes():
    assert combine_gametes("AB", "ab") == ("Aa", "Bb")

def test_combine_gametes_normalizes_separately():
    assert combine_gametes("aB", "Ab") == ("Aa", "Bb")


def test_combine_gametes_raises_on_len_mismatch():
    with pytest.raises(ValueError, match="same number of genes"):
        combine_gametes("A", "AB")

def test_combine_gametes_raises_on_diff_letters():
    with pytest.raises(ValueError):
        combine_gametes("A", "B")

# testing determine_phenotype

def test_determine_phenotype_homozygous_dom_is_dom():
    assert determine_phenotype("AA") == "Dominant"

def test_determine_phenotype_works_for_other_letter():
    assert determine_phenotype("BB") == "Dominant"
    assert determine_phenotype("bb") == "Recessive"

def test_determine_phenotype_raises_on_invalid_genotype():
    with pytest.raises(ValueError):
        determine_phenotype("AB")
    with pytest.raises(ValueError):
        determine_phenotype("A")



