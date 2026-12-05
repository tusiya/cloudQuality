
import pandas as pd
import re
import structure as st
import ahpy as a

from pathlib import Path
from statistics import geometric_mean


# ============================================================
# READ SURVEY
# ============================================================

def read_survey():
    survey = pd.read_csv("resources/" + st.FILENAME + ".csv")
    survey = st.change_survey_colnames(survey)
    return survey


# ============================================================
# DATA CLEANING
# ============================================================

def normalize_age_group(value):
    match = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", str(value))

    if match:
        lower = int(match.group(1))
        return f"{lower} - {lower + 9 if lower != 18 else 24}"

    return value


def data_cleaning(survey):
    for crit in st.data_removing_criteria:
        survey = survey[survey[crit[0]] != crit[1]]

    survey["Wiek"] = survey["Wiek"].apply(normalize_age_group)

    # These two questions are not part of the metrics model.
    # W10 deliberately remains in the dataframe but is not used
    # in any AHP comparison.
    survey = survey.drop(columns=[
        "O12 Współistnienie z innymi usługami",
        "W3 Współistnienie z innymi usługami vs Zgodność formatów danych"
    ])

    return survey.reset_index(drop=True)


# ============================================================
# OPINION DATA
# ============================================================

def rename_opinion_columns(opinions):
    opinions = opinions.rename(columns=st.OPINION_COLUMN_NAMES)

    for model_name, survey_name in st.HEURISTIC_COLUMN_NAMES.items():
        opinions[model_name] = opinions[survey_name]

    return opinions[st.MODEL_COLUMN_ORDER]


def get_opinions(survey):
    opinion_columns = [
        column for column in survey.columns
        if column.startswith("O")
    ]

    return survey[opinion_columns].copy()


def convert_opinions_to_numeric(opinions):
    answer_mapping = {
        "Bardzo źle": 1,
        "Raczej źle": 2,
        "Średnio / nie mam zdania": 3,
        "Raczej dobrze": 4,
        "Bardzo dobrze": 5
    }

    return opinions.replace(answer_mapping).fillna(3).astype(int)


# ============================================================
# CATEGORY FILTERING
# ============================================================

def choose_category(survey):
    print("\n\nDOSTĘPNE KATEGORIE UŻYTKOWNIKÓW:")

    cols = [
        c for c in survey.columns
        if not re.match(r"^[OW]\d", str(c))
    ]

    options = {}
    option_num = 1

    for col in cols:
        counts = survey[col].value_counts()
        options[col] = {}

        for value in counts[counts > 4].index:
            options[col][option_num] = value
            option_num += 1

    for col, values in options.items():
        print(f"\n{col}")
        print("─" * 50)

        for option_id, value in values.items():
            print(f"{option_id:>3} │ {value}")

    return options


def filter_survey_by_categories(survey, options, selections=None):
    if selections is None:
        return survey.reset_index(drop=True)

    selections = set(selections)

    valid_numbers = {
        number
        for values in options.values()
        for number in values
    }

    invalid = selections - valid_numbers

    if invalid:
        raise ValueError(f"Invalid category numbers: {invalid}")

    for category, values in options.items():
        selected_values = [
            value
            for number, value in values.items()
            if number in selections
        ]

        if selected_values:
            survey = survey[survey[category].isin(selected_values)]

    print(f"\nRespondents included: {len(survey)}")

    return survey.reset_index(drop=True)


# ============================================================
# AHP CALCULATIONS
# ============================================================

def convert_to_ahp(value):
    value = float(value)

    if value == 5:
        return 1.0
    elif value > 5:
        return 1 + 4 * (value - 5) / 5
    else:
        return 1 / (1 + 4 * (5 - value) / 5)


def aggregate_comparisons(survey, parent, comparison_definitions):
    comparisons = {}

    for column, first, second in comparison_definitions:
        if column not in survey.columns:
            raise ValueError(
                f"Missing survey column '{column}' "
                f"for AHP parent '{parent}'."
            )

        values = pd.to_numeric(
            survey[column],
            errors="coerce"
        ).dropna()

        ratios = values.apply(convert_to_ahp)

        if ratios.empty:
            raise ValueError(
                f"No valid responses found in '{column}' "
                f"for AHP parent '{parent}'."
            )

        comparisons[(first, second)] = geometric_mean(ratios)

    # Add explicitly neutral comparisons where the questionnaire
    # does not provide the required pairwise answers.
    for first, second in st.NEUTRAL_COMPARISONS.get(parent, []):
        comparisons[(first, second)] = st.NEUTRAL_COMPARISON_VALUE

    return comparisons


def create_comparison(survey, parent, definitions):
    comparisons = aggregate_comparisons(
        survey,
        parent,
        definitions
    )

    return a.Compare(
        name=parent,
        comparisons=comparisons,
        precision=3
    )


# ============================================================
# WEIGHT RETRIEVAL
# ============================================================

def get_parent_weights(survey, parent, children):

    # Explicitly assigned weights, e.g. Heurystyka 2 and 4.
    if parent in st.FIXED_WEIGHTS:
        weights = st.FIXED_WEIGHTS[parent]

        if set(weights) != set(children):
            raise ValueError(
                f"Fixed weights for '{parent}' do not match "
                f"its children in OUTPUT_HIERARCHY."
            )

        return weights

    # A parent with one child does not require pairwise comparison.
    if len(children) == 1:
        return {children[0]: 1.0}

    # Root-level comparisons.
    if parent == "Model jakości":
        definitions = st.root_comparisons

    # All other multi-child parents.
    else:
        definitions = st.pairwise_comparisons.get(parent)

    if definitions is None:
        raise ValueError(
            f"No AHP comparisons or fixed weights defined for '{parent}'."
        )

    comparison = create_comparison(
        survey,
        parent,
        definitions
    )

    weights = dict(comparison.target_weights)

    missing = set(children) - set(weights)

    if missing:
        raise ValueError(
            f"AHP did not produce weights for {parent}: {sorted(missing)}"
        )

    return weights


# ============================================================
# EXPORT AHP WEIGHTS
# ============================================================

def get_output_rows(survey):
    rows = []

    for parent, children in st.OUTPUT_HIERARCHY.items():
        weights = get_parent_weights(
            survey,
            parent,
            children
        )

        for child in children:
            rows.append({
                "parent_name": parent,
                "child_name": child,
                "weight": weights[child]
            })

    return rows


def export_weights(survey, category_num):
    rows = get_output_rows(survey)

    output = pd.DataFrame(rows)

    output.to_csv(
        f"../../stats/{category_num}_weights.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Exported {len(output)} hierarchy relationships.")


# ============================================================
# EXPORT USER SCORES
# ============================================================

def export_user_surveys(survey, category_num):
    opinions = get_opinions(survey)
    opinions = convert_opinions_to_numeric(opinions)
    opinions = rename_opinion_columns(opinions)

    opinions.to_csv(
        f"../../stats/{category_num}_user_surveys.csv",
        index=False
    )


# ============================================================
# MAIN WORKFLOW
# ============================================================

def prepare_intuition():
    survey = read_survey()
    survey = data_cleaning(survey)
    options = choose_category(survey)

    return survey, options


def intuition(survey, options, selections=None):

    # Create stats directory.
    Path("../../stats").mkdir(parents=True, exist_ok=True)

    # Category 0: complete dataset.
    print("\n========== CATEGORY 0: BASE ==========")

    base_survey = survey.copy()

    export_user_surveys(base_survey, 0)
    export_weights(base_survey, 0)

    # Iterate over every available category.
    for category, values in options.items():
        for category_num, value in values.items():

            print(
                f"\n========== CATEGORY {category_num}: "
                f"{category} = {value} =========="
            )

            filtered_survey = filter_survey_by_categories(
                survey.copy(),
                options,
                [category_num]
            )

            export_user_surveys(filtered_survey, category_num)
            export_weights(filtered_survey, category_num)

    print("\n========== EXPORT COMPLETE ==========")

    return survey
