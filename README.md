# GeneticCalc

This is a genetic cross calculator. You enter the genotypes of two parents (like Aa and Aa) and it shows the possible genotypes and phenotypes of the offspring, like a Punnett square.

It is written in Python and the GUI uses PySide6 (Qt Quick / QML).

## Features

- Crosses with 1 to 5 genes (Gene A to Gene E). Gene A is always on; turn on genes B to E with the switch next to each gene.
- Three dominance types per gene:
  - **Mendelian** (complete dominance): Aa looks like AA
  - **Incomplete**: Aa shows an in-between trait
  - **Codominance**: Aa shows both traits
- **Regulation** between neighboring genes: a gene can be *activated* or *inhibited* by the gene before it. If it is switched off, its trait shows as "Not expressed".
- **Recombination (linkage)**: set the recombination % from each gene to the next one (0 = completely linked, 50 = independent).
- Results tables:
  - **Genotypic Outcomes**: each genotype with its frequency (%) and count (Punnett boxes, or expected count out of 1000 when genes are linked)
  - **Phenotypic Outcomes**: each phenotype with its frequency (%)
- **Export to CSV** saves the latest results.
- **Clear** resets all inputs and results.

## What you need

- Python 3.14 or newer (the version set in `pyproject.toml`)
- PySide6 6.11.2 or newer
- Git
- pytest (only to run the tests)
- PyInstaller (only to build the .exe)

## How to set it up

Clone the repo:

```
git clone https://github.com/UNO-CSCI4830/GeneticCalc.git
cd GeneticCalc
```

Install the dependencies. **Option 1**, with pip:

```
pip install PySide6
```


## How to run it

From inside the GeneticCalc folder:

```
python main.py
```


## How to use it

1. Pick **Allele 1** and **Allele 2** for each gene, for both parents.
2. To add more genes, turn on the switch next to Gene B, C, D or E. A gene can only be turned on if the gene before it is on.
3. Choose the **Dominance** type for each gene. It applies to both parents.
4. (Optional) Choose the **Regulation** for genes B to E.
5. (Optional) Set **Recomb. %** to the next gene. Leave it at 50 for a normal Punnett square.
6. Click **Calculate Cross**.
7. Click **Export to CSV** to save the results.

**Allele order matters for linked genes.** Allele 1 boxes are one chromosome and Allele 2 boxes are the other. For example, A / a and B / b means AB is on one chromosome and ab is on the other. A / a and b / B means Ab and aB. If Recomb. % is 50, the order does not change the result.

## How to run the tests

Install pytest, then run it from inside the GeneticCalc folder:

```
pip install pytest
pytest
```

The tests are in `test_genetics.py`. They check genotype validation, gametes, combining gametes, phenotypes, a sample Aa x Aa cross, and invalid input.

## How to build the .exe (Windows)

```
pip install pyinstaller
python -m PyInstaller main.spec
```


## Files

- `main.py` - starts the app
- `backend.py` - connects the GUI buttons to the calculations and writes the CSV file
- `genetics.py` - basic cross math (validating genotypes, gametes, Punnett square, complete dominance)
- `advanced_genetics.py` - dominance types, regulation, recombination (linkage), and the 1-5 gene limit
- `test_genetics.py` - tests (pytest)
- `qml/gencalcuiv3.qml` - main window
- `qml/GeneInputGroupv3.qml` - the input box for one gene
- `main.spec` - PyInstaller settings for building the .exe
- `pyproject.toml`, `uv.lock` - project settings and dependency versions

## Assumptions

- Each gene has two alleles, written as one letter (uppercase = dominant, lowercase = recessive).
- Without linkage, genes sort independently (independent assortment).
- With linkage, crossovers between genes happen independently of each other (no interference).
- Regulation only looks at the gene right before: a gene is "active" if it has at least one uppercase allele.

## Team

- Ben - GUI
- Liz - monohybrid logic and basic test
- Matt - connecting the logic to the GUI
- Brady - more test cases
- Geovany - README and documentation
