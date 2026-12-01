"""
Name: Matt Gagne
Team Project: Genetic Calculator
Tests: {
       calculate_cross,
       calculate_phenotype_frequencies,
       generate_gametes
       } within genetics.py
Framework: pytest
"""

import pytest
from genetics.py import (
    calculate_cross,
    calculate_phenotype_frequencies,
    generate_gametes,
    )
    
#Unit Tests for generate_gametes

def test_gametes_heterozygous_gene_gives_both_alleles():
    assert generate_gametes(["Aa"]) == ["A", "a"]

#Unit tests for calculate_cross

#Unit tests for phenotype_frequencies
       
       