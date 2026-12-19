# SensCritique Takeout

[![PyPI status][pypi-image]][pypi]
[![Build status][build-image]][build]
[![Code coverage][codecov-image]][codecov]
[![Code Quality][codacy-image]][codacy]

This repository contains Python code to export your data from [SensCritique.com](https://www.senscritique.com).

Data is fetched through SensCritique's GraphQL API (`apollo.senscritique.com`), which the website itself uses. The legacy `old.senscritique.com` endpoint was shut down by SensCritique in November 2023.

## Installation

The code is packaged for [PyPI](https://pypi.org/project/senscritique/), so that the installation consists in running:

```bash
pip install senscritique
```

## Usage

### Library (« collection »)

A library can be downloaded as follows:

```python
import senscritique

# Download in JSON format the library of the given user
data = senscritique.parse_and_cache(user_name='wok', data_type='collection')
```

### Reviews (« critiques »)

Reviews can be downloaded as follows:

```python
import senscritique

# Download in JSON format the reviews of the given user
data = senscritique.parse_and_cache(user_name='wok', data_type='critiques')
```

### Rankings (« listes »)

Rankings can be downloaded as follows:

```python
import senscritique

# Download in JSON format the rankings of the given user
data = senscritique.parse_and_cache(user_name='wok', data_type='listes')
```

### Command line

The same data can be downloaded from the command line:

```bash
python -m senscritique <user_name> <data_type>
```

For example:

```bash
python -m senscritique wok collection
```

The downloaded data is cached as a JSON file in the `data/` folder.

## Tests

```bash
pip install pytest
pytest
```

The test suite runs offline against mocked GraphQL responses. To also run a smoke test against the live SensCritique API:

```bash
SENS_CRITIQUE_LIVE=1 pytest
```

## References

- [Google Takeout](https://en.wikipedia.org/wiki/Google_Takeout)

<!-- Definitions for badges -->

[pypi]: <https://pypi.python.org/pypi/senscritique>
[pypi-image]: <https://badge.fury.io/py/senscritique.svg>

[build]: <https://github.com/woctezuma/SensCritique-Takeout/actions>
[build-image]: <https://github.com/woctezuma/SensCritique-Takeout/workflows/Python package/badge.svg?branch=master>
[publish-image]: <https://github.com/woctezuma/SensCritique-Takeout/workflows/Upload Python Package/badge.svg?branch=master>

[codecov]: <https://codecov.io/gh/woctezuma/SensCritique-Takeout>
[codecov-image]: <https://codecov.io/gh/woctezuma/SensCritique-Takeout/branch/master/graph/badge.svg>

[codacy]: <https://www.codacy.com/app/woctezuma/SensCritique-Takeout>
[codacy-image]: <https://api.codacy.com/project/badge/Grade/5414284721184d139b48023a0467858d>
