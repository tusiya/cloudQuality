# cloudQuality

[![PyPI - Version](https://img.shields.io/pypi/v/cloudquality.svg)](https://pypi.org/project/cloudquality)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/cloudquality.svg)](https://pypi.org/project/cloudquality)

-----

## Table of Contents

- [cloudQuality](#cloudquality)
  - [Table of Contents](#table-of-contents)
  - [Installation](#installation)
  - [License](#license)
  - [Information](#information)
  - [Use examples](#use-examples)
    - ['model\_manipulation\_example':](#model_manipulation_example)
    - ['variants.intuition':](#variantsintuition)
    - [Other files:](#other-files)

## Installation

```console
pip install cloudquality
```

## License

`cloudquality` is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.


## Information

This is our engineering project :D

## Use examples

If you want to use the input files we provided (for MS Teams cloud software), the simplest way is to just utilise the `presentation.ipynb` notebook provided in `./src`. You can select the user groups there, the output gets saved to a file `aggregation_comparison.csv` and you can see a few interesting plots as well.

If you want to change the input data, you need to switch the input files, change dictionaries in `structure` and change the implementation of data cleaning in `variants.intuition`. Then, you would be able to use the `presentation` notebook to generate output as well.

The default output file is `aggregation_comparison.csv` in the main project folder.

### 'model_manipulation_example':

This file contains ready example on small quality model that focuses on presenting different model and evaluation scenario manipulation possibilities. In particular it presents ways to:

- register custom transformation
- create custom model from json dictionary
- update model node by adding new subelement
- create model payload and apply expert weights
- design custom evaluation scenario
- present results in readable way

### 'variants.intuition':

This file takes the input in the form of a .csv file (placed originally in the resources folder) with the outcomes of the survey and transforms the data into two files: `weights.csv` and `user_surveys.csv` that will serve as output for further analysis.

At first, this module performs basic data cleaning.
It also has a function printing the possible selection of user groups and then filters the surey data by the choice.
Finally, it utilizes the `AHPy` library's `Compare` class and its functions to calculate the contents of the `weights.csv` file.

There are two helper functions that implement the whole workflow:
- `prepare_intuition` that returns the cleaned survey data and the selection of filtering options along with printing the possible filtering options to the screen
- `intuition` takes the output of the function mentioned above as input, along with the selection made by the user (default option is 'None'). It returns the filtered survey and saves the opinions and weights i a structured format into output files.

### Other files:

There are also other modules created to make the usage of the package simpler:
- `pres` - contains helper functions used in the `presentation` notebook
- `visualizations` - contains code that creates plots of various data (used for demographics and results comparison plots), also included in the notebook
