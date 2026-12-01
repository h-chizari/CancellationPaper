# Reproducibility Environment

## 1. Reference Environment

The unified MOVER EPIC Dataset v1 was constructed and structurally validated using the following environment:

| Component | Version |
|---|---|
| Python | 3.14.0 |
| Operating system | macOS (Darwin 24.6.0) |
| Runtime architecture | x86_64 |
| NumPy | 2.5.5 |
| pandas | 3.1.1 |
| scikit-learn | 1.9.1 |
| SciPy | 1.18.1 |

## 2. Dependency Management

All installed Python package versions are recorded in `requirements.txt`.

The reference environment passed the dependency consistency check:

`No broken requirements found.`

## 3. Environment Setup

Using Python 3.14.0, create an isolated virtual environment from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Verify the Python version before running the data preparation pipeline.

## 4. Reproducibility Requirements

- Use identical authorised MOVER EPIC source data.
- Use the recorded Python and dependency versions where possible.
- Preserve the fixed random seed of 42.
- Preserve MRN-based patient grouping.
- Preserve the original 70/15/15 partition assignments.
- Run the final dataset validation script.
- Compare dataset fingerprints and cohort statistics against the reference manifests.

Cross-platform reproduction must be independently verified.

## 5. Modelling Environment

This environment describes the data preparation and validation pipeline.

Additional dependencies required for predictive modelling and scheduling optimisation will be documented separately during subsequent research stages.

The frozen Dataset v1 must not be modified during model-specific preprocessing.