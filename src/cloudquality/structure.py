criteria = ["Funcjonalność", "Wydajność", "Satysfakcja użytkowników", "Wiarygodność", "Elastyczność", "Ochrona"]

subcriteria = {
    "Funcjonalność": ["Kompletność funcjonalna", "Poprawność funkcjonalna"],
    "Wydajność": ["Wydajność czasowa", "Efektywność interakcji"],
    "Satysfakcja użytkowników": ["Łatwość użycia", "Zrozumiałość obsługi", "Łatwość opanowania obsługi"],
    "Wiarygodność": ["Odporność na błędy użytkownika", "Niezawodność"],
    "Elastyczność": ["Integracyjność", "Konfigurowalność"],
    "Ochrona": ["Poufność"]
}

subsubcriteria = {
    "Kompletność funcjonalna": ["Pokrycie funkcjonalne"],
    "Poprawność funkcjonalna": ["Poprawność funkcjonalna"],
    "Wydajność czasowa": ["Średni czas reakcji", "Prawidłowy czas reakcji"],
    "Efektywność interakcji": ["Liczba kroków potrzebnych do wykonania zadania"],
    "Łatwość użycia":["Sukces zadania użytkownika"],
    "Zrozumiałość obsługi": ["Możliwość monitorowania"],
    "Łatwość opanowania obsługi": ["Samoopis interfejsu użytkownika", "Ustawienie wartości domyślnych"],
    "Odporność na błędy użytkownika": ["Możliwość anulowania działań", "Ochrona przed błędami użytkownika"],
    "Niezawodność": ["Dostępność usługi"],
    "Integracyjność": ["Współistnienie z innymi usługami", "Zgodność formatów danych"],
    "Konfigurowalność": ["Funkcjonalna możliwość personalizacji", "Konfigurowalność interfejsu użytkownika"],
    "Poufność": ["Kontrola dostępu"]
}
=======

from itertools import combinations

FILENAME = "scores_ver_2"


# ============================================================
# HIERARCHY — follows STANDARD_MODEL_SCHEMA
# ============================================================

criteria = [
    "Funkcjonalność",
    "Wydajność",
    "Satysfakcja",
    "Wiarygodność",
    "Elastyczność",
    "Ochrona"
]

subcriteria = {
    "Funkcjonalność": [
        "Kompletność funkcjonalna",
        "Poprawność funkcjonalna"
    ],
    "Wydajność": [
        "Wydajność czasowa",
        "Efektywność interakcji"
    ],
    "Satysfakcja": [
        "Łatwość użycia",
        "Zrozumiałość",
        "Łatwość opanowania usługi",
        "Odporność na błędy użytkownika"
    ],
    "Wiarygodność": [
        "Niezawodność"
    ],
    "Elastyczność": [
        "Integracyjność",
        "Konfigurowalność"
    ],
    "Ochrona": [
        "Poufność"
    ]
}

subsubcriteria = {
    "Kompletność funkcjonalna": [
        "Pokrycie funkcjonalne"
    ],
    "Poprawność funkcjonalna": [
        "Poprawność funkcjonalna metryka"
    ],
    "Wydajność czasowa": [
        "Prawidłowy czas reakcji"
    ],
    "Efektywność interakcji": [
        "Liczba kroków"
    ],
    "Łatwość użycia": [
        "Sukces zadania użytkownika"
    ],
    "Zrozumiałość": [
        "Możliwość monitorowania"
    ],
    "Łatwość opanowania usługi": [
        "Samoopis interfejsu użytkownika",
        "Ustawienie wartości domyślnych"
    ],
    "Odporność na błędy użytkownika": [
        "Możliwość anulowania działań",
        "Ochrona przed błędami użytkownika"
    ],
    "Niezawodność": [
        "Dostępność Usługi"
    ],
    "Integracyjność": [
        "Zgodność formatów danych"
    ],
    "Konfigurowalność": [
        "Funkcjonalna możliwość personalizacji",
        "Konfigurowalność interfejsu użytkownika"
    ],
    "Poufność": [
        "Kontrola dostępu"
    ]
}

heuristic_hierarchy = {
    "Możliwość monitorowania": [
        "Heurystyka 1"
    ],
    "Samoopis interfejsu użytkownika": [
        "Heurystyka 2",
        "Heurystyka 4"
    ],
    "Ustawienie wartości domyślnych": [
        "Heurystyka 6"
    ],
    "Możliwość anulowania działań": [
        "Heurystyka 3"
    ],
    "Ochrona przed błędami użytkownika": [
        "Heurystyka 5"
    ]
}


# ============================================================
# SPECIAL WEIGHT HANDLING
# ============================================================

# Heuristics 2 and 4 represent the same analytical criterion.
# Its weight is therefore divided equally between them.
FIXED_WEIGHTS = {
    "Samoopis interfejsu użytkownika": {
        "Heurystyka 2": 0.5,
        "Heurystyka 4": 0.5
    }
}

# The questionnaire does not compare error tolerance with the
# other three Satisfaction criteria. Neutral comparisons (1:1)
# complete the matrix without using W10.
NEUTRAL_COMPARISONS = {
    "Satysfakcja": [
        ("Łatwość użycia", "Odporność na błędy użytkownika"),
        ("Zrozumiałość", "Odporność na błędy użytkownika"),
        ("Łatwość opanowania usługi", "Odporność na błędy użytkownika")
    ]
}

NEUTRAL_COMPARISON_VALUE = 1.0


# ============================================================
# SURVEY COLUMN NAMES
# W10 remains mapped, but is not used in AHP.
# ============================================================

def change_survey_colnames(survey):
    cols = list(survey.columns)

    if len(cols) < 47:
        raise ValueError(
            f"Expected at least 47 survey columns, got {len(cols)}"
        )

    cols[1] = "Wiek"
    cols[2] = "Grupa"
    cols[3] = "Częstotliwość użytkowania"
    cols[4] = "Kompetencje cyfrowe"

    # Opinion questions
    cols[5] = "O1 Pokrycie funkcjonalne"
    cols[6] = "O2 Poprawność funkcjonalna"
    cols[7] = "O3 Średni czas reakcji"
    cols[8] = "O4 Liczba kroków potrzebnych do wykonania zadania"
    cols[9] = "O5 Sukces zadania użytkownika"
    cols[10] = "O6 Możliwość monitorowania"
    cols[11] = "O7 Samoopis interfejsu użytkownika"
    cols[12] = "O8 Ustawienie wartości domyślnych"
    cols[13] = "O9 Możliwość anulowania działań"
    cols[14] = "O10 Ochrona przed błędami użytkownika"
    cols[15] = "O11 Dostępność usługi"
    cols[16] = "O12 Współistnienie z innymi usługami"
    cols[17] = "O13 Zgodność formatów danych"
    cols[18] = "O14 Funkcjonalna możliwość personalizacji"
    cols[19] = "O15 Konfigurowalność interfejsu użytkownika"
    cols[20] = "O16 Kontrola dostępu"

    # Pairwise questions
    cols[21] = "W1 Samoopis interfejsu użytkownika vs Ustawienie wartości domyślnych"
    cols[22] = "W2 Możliwość anulowania działań vs Ochrona przed błędami użytkownika"
    cols[23] = "W3 Współistnienie z innymi usługami vs Zgodność formatów danych"
    cols[24] = "W4 Funkcjonalna możliwość personalizacji vs Konfigurowalność interfejsu użytkownika"

    cols[25] = "W5 Kompletność funkcjonalna vs Poprawność funkcjonalna"
    cols[26] = "W6 Wydajność czasowa vs Efektywność interakcji"
    cols[27] = "W7 Łatwość użycia vs Zrozumiałość obsługi"
    cols[28] = "W8 Łatwość użycia vs Łatwość opanowania obsługi"
    cols[29] = "W9 Zrozumiałość obsługi vs Łatwość opanowania obsługi"

    # Kept in the survey mapping, excluded from AHP.
    cols[30] = "W10 Odporność na błędy użytkownika vs Niezawodność"

    cols[31] = "W11 Integracyjność vs Konfigurowalność"

    # Root comparisons — original questionnaire wording
    cols[32] = "W12 Funkcjonalność vs Wydajność"
    cols[33] = "W13 Funkcjonalność vs Satysfakcja użytkowników"
    cols[34] = "W14 Funkcjonalność vs Wiarygodność"
    cols[35] = "W15 Funkcjonalność vs Elastyczność"
    cols[36] = "W16 Funkcjonalność vs Ochrona"
    cols[37] = "W17 Wydajność vs Satysfakcja użytkowników"
    cols[38] = "W18 Wydajność vs Wiarygodność"
    cols[39] = "W19 Wydajność vs Elastyczność"
    cols[40] = "W20 Wydajność vs Ochrona"
    cols[41] = "W21 Satysfakcja użytkowników vs Wiarygodność"
    cols[42] = "W22 Satysfakcja użytkowników vs Elastyczność"
    cols[43] = "W23 Satysfakcja użytkowników vs Ochrona"
    cols[44] = "W24 Wiarygodność vs Elastyczność"
    cols[45] = "W25 Wiarygodność vs Ochrona"
    cols[46] = "W26 Elastyczność vs Ochrona"

    survey.columns = cols
    return survey.drop(columns=survey.columns[0])


# ============================================================
# RESPONDENT FILTERING
# ============================================================

data_removing_criteria = [
    ["Wiek", "Mniej niż 18"],
    ["Grupa", "W ogóle nie korzystam"]
]


# ============================================================
# PAIRWISE COMPARISONS
# W10 is deliberately excluded.
# ============================================================

pairwise_comparisons = {
    "Funkcjonalność": [
        (
            "W5 Kompletność funkcjonalna vs Poprawność funkcjonalna",
            "Kompletność funkcjonalna",
            "Poprawność funkcjonalna"
        )
    ],

    "Wydajność": [
        (
            "W6 Wydajność czasowa vs Efektywność interakcji",
            "Wydajność czasowa",
            "Efektywność interakcji"
        )
    ],

    "Satysfakcja": [
        (
            "W7 Łatwość użycia vs Zrozumiałość obsługi",
            "Łatwość użycia",
            "Zrozumiałość"
        ),
        (
            "W8 Łatwość użycia vs Łatwość opanowania obsługi",
            "Łatwość użycia",
            "Łatwość opanowania usługi"
        ),
        (
            "W9 Zrozumiałość obsługi vs Łatwość opanowania obsługi",
            "Zrozumiałość",
            "Łatwość opanowania usługi"
        )
    ],

    "Łatwość opanowania usługi": [
        (
            "W1 Samoopis interfejsu użytkownika vs Ustawienie wartości domyślnych",
            "Samoopis interfejsu użytkownika",
            "Ustawienie wartości domyślnych"
        )
    ],

    "Odporność na błędy użytkownika": [
        (
            "W2 Możliwość anulowania działań vs Ochrona przed błędami użytkownika",
            "Możliwość anulowania działań",
            "Ochrona przed błędami użytkownika"
        )
    ],

    "Elastyczność": [
        (
            "W11 Integracyjność vs Konfigurowalność",
            "Integracyjność",
            "Konfigurowalność"
        )
    ],

    "Konfigurowalność": [
        (
            "W4 Funkcjonalna możliwość personalizacji vs Konfigurowalność interfejsu użytkownika",
            "Funkcjonalna możliwość personalizacji",
            "Konfigurowalność interfejsu użytkownika"
        )
    ]
}


# ============================================================
# ROOT COMPARISONS
# Survey labels map to the metrics model names.
# ============================================================

ROOT_SURVEY_COLUMNS = {
    ("Funkcjonalność", "Wydajność"):
        "W12 Funkcjonalność vs Wydajność",
    ("Funkcjonalność", "Satysfakcja"):
        "W13 Funkcjonalność vs Satysfakcja użytkowników",
    ("Funkcjonalność", "Wiarygodność"):
        "W14 Funkcjonalność vs Wiarygodność",
    ("Funkcjonalność", "Elastyczność"):
        "W15 Funkcjonalność vs Elastyczność",
    ("Funkcjonalność", "Ochrona"):
        "W16 Funkcjonalność vs Ochrona",
    ("Wydajność", "Satysfakcja"):
        "W17 Wydajność vs Satysfakcja użytkowników",
    ("Wydajność", "Wiarygodność"):
        "W18 Wydajność vs Wiarygodność",
    ("Wydajność", "Elastyczność"):
        "W19 Wydajność vs Elastyczność",
    ("Wydajność", "Ochrona"):
        "W20 Wydajność vs Ochrona",
    ("Satysfakcja", "Wiarygodność"):
        "W21 Satysfakcja użytkowników vs Wiarygodność",
    ("Satysfakcja", "Elastyczność"):
        "W22 Satysfakcja użytkowników vs Elastyczność",
    ("Satysfakcja", "Ochrona"):
        "W23 Satysfakcja użytkowników vs Ochrona",
    ("Wiarygodność", "Elastyczność"):
        "W24 Wiarygodność vs Elastyczność",
    ("Wiarygodność", "Ochrona"):
        "W25 Wiarygodność vs Ochrona",
    ("Elastyczność", "Ochrona"):
        "W26 Elastyczność vs Ochrona"
}

root_comparisons = [
    (
        ROOT_SURVEY_COLUMNS[(first, second)],
        first,
        second
    )
    for first, second in combinations(criteria, 2)
]


# ============================================================
# OPINION COLUMN MAPPING
# ============================================================

OPINION_COLUMN_NAMES = {
    "O1 Pokrycie funkcjonalne": "Pokrycie funkcjonalne",
    "O2 Poprawność funkcjonalna": "Poprawność funkcjonalna metryka",
    "O3 Średni czas reakcji": "Prawidłowy czas reakcji",
    "O4 Liczba kroków potrzebnych do wykonania zadania": "Liczba kroków",
    "O5 Sukces zadania użytkownika": "Sukces zadania użytkownika",
    "O6 Możliwość monitorowania": "Możliwość monitorowania",
    "O7 Samoopis interfejsu użytkownika": "Samoopis interfejsu użytkownika",
    "O8 Ustawienie wartości domyślnych": "Ustawienie wartości domyślnych",
    "O9 Możliwość anulowania działań": "Możliwość anulowania działań",
    "O10 Ochrona przed błędami użytkownika": "Ochrona przed błędami użytkownika",
    "O11 Dostępność usługi": "Dostępność Usługi",
    "O13 Zgodność formatów danych": "Zgodność formatów danych",
    "O14 Funkcjonalna możliwość personalizacji": "Funkcjonalna możliwość personalizacji",
    "O15 Konfigurowalność interfejsu użytkownika": "Konfigurowalność interfejsu użytkownika",
    "O16 Kontrola dostępu": "Kontrola dostępu"
}


# ============================================================
# OUTPUT HIERARCHY
# ============================================================

OUTPUT_HIERARCHY = {
    "Model jakości": criteria,
    **subcriteria,
    **subsubcriteria,
    **heuristic_hierarchy
}


# ============================================================
# HEURISTIC COLUMN MAPPING
# ============================================================

HEURISTIC_COLUMN_NAMES = {
    "Heurystyka 1": "Możliwość monitorowania",
    "Heurystyka 2": "Samoopis interfejsu użytkownika",
    "Heurystyka 3": "Możliwość anulowania działań",
    "Heurystyka 4": "Samoopis interfejsu użytkownika",
    "Heurystyka 5": "Ochrona przed błędami użytkownika",
    "Heurystyka 6": "Ustawienie wartości domyślnych"
}


# ============================================================
# FINAL MODEL COLUMN ORDER
# ============================================================

MODEL_COLUMN_ORDER = [
    "Pokrycie funkcjonalne",
    "Poprawność funkcjonalna metryka",
    "Prawidłowy czas reakcji",
    "Liczba kroków",
    "Sukces zadania użytkownika",
    "Heurystyka 1",
    "Heurystyka 2",
    "Heurystyka 3",
    "Heurystyka 4",
    "Heurystyka 5",
    "Heurystyka 6",
    "Dostępność Usługi",
    "Zgodność formatów danych",
    "Funkcjonalna możliwość personalizacji",
    "Konfigurowalność interfejsu użytkownika",
    "Kontrola dostępu"
]


def rename_opinion_columns(survey):
    opinions = survey[list(OPINION_COLUMN_NAMES.keys())].rename(
        columns=OPINION_COLUMN_NAMES
    )

    for heuristic, survey_name in HEURISTIC_COLUMN_NAMES.items():
        opinions[heuristic] = opinions[survey_name]

    return opinions[MODEL_COLUMN_ORDER]
>>>>>>> presentation
