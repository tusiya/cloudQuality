import re

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


# ==================================================
# HELPERS
# ==================================================

def finish_plot(fig, show=True):
    """Display a figure and close it afterwards."""

    fig.tight_layout()

    if show:
        plt.show()

    plt.close(fig)


def get_winter_colors(n):
    """Return distinct colors progressing from green through blue to pink."""

    palette = [
        "#2D9B50",
        "#55B86B",
        "#36B6A0",
        "#2496C5",
        "#3155A4",
        "#6855A5",
        "#A45B9B",
        "#D46A9B",
        "#EF91B5",
    ]

    if n <= 0:
        return []

    cmap = LinearSegmentedColormap.from_list(
        "green_blue_pink",
        palette
    )

    return [
        cmap(i / max(n - 1, 1))
        for i in range(n)
    ]


def get_demographic_columns(survey):
    """Return columns that are not opinion/heuristic columns."""

    return [
        col for col in survey.columns
        if not re.match(r"^[OW]\d", str(col))
    ]


# ==================================================
# SURVEY VISUALIZATIONS
# ==================================================

def plot_demographics(survey, show=True):
    """Display demographic distributions in two wide columns."""

    columns = get_demographic_columns(survey)

    if not columns:
        print("Nie znaleziono kolumn demograficznych.")
        return

    n_columns = 2
    n_rows = (len(columns) + 1) // 2

    fig, axes = plt.subplots(
        n_rows,
        n_columns,
        figsize=(16, 4.5 * n_rows),
        squeeze=False
    )

    axes = axes.flatten()

    for ax, column in zip(axes, columns):
        counts = survey[column].value_counts(dropna=False)

        if column == "Wiek":
            counts.plot(
                kind="bar",
                ax=ax,
                width=0.7,
                color=get_winter_colors(len(counts))
            )

            ax.set_xlabel("Wiek")
            ax.tick_params(axis="x", rotation=0)

        else:
            labels = [
                str(i + 1)
                for i in range(len(counts))
            ]

            bars = ax.bar(
                labels,
                counts.values,
                width=0.6,
                color=get_winter_colors(len(counts))
            )

            legend_labels = [
                f"{label}: {value}"
                for label, value in zip(counts.index, counts.values)
            ]

            ax.legend(
                bars,
                legend_labels,
                title=column,
                loc="upper center",
                bbox_to_anchor=(0.5, -0.15),
                ncol=1 if column in columns[-2:] else 2,
                fontsize=9,
                title_fontsize=10,
                frameon=False
            )

            ax.set_xlabel("")
            ax.set_xticks([])

        ax.set_title(column, fontsize=12)
        ax.set_ylabel("Liczba respondentów")
        ax.tick_params(axis="both", labelsize=9)
        ax.set_ylim(bottom=0)

    for ax in axes[len(columns):]:
        ax.set_visible(False)

    fig.suptitle("Rozkład kategorii respondentów", fontsize=15)

    fig.subplots_adjust(
        left=0.08,
        right=0.95,
        top=0.92,
        bottom=0.12,
        hspace=0.65,
        wspace=0.25
    )

    if show:
        plt.show()

    plt.close(fig)


def plot_opinion_statistics(opinions, show=True):
    """Display descriptive statistics and opinion visualizations."""

    numeric = opinions.select_dtypes(include="number")

    if numeric.empty:
        print("Nie znaleziono numerycznych kolumn z ocenami.")
        return

    # Statystyki opisowe
    description = numeric.describe().T
    description["mediana"] = numeric.median()

    print("\nStatystyki ocen:")
    display(description)

    # Średnie oceny
    means = numeric.mean().sort_values()

    fig, ax = plt.subplots(figsize=(9, 5))

    means.plot(
        kind="barh",
        ax=ax,
        color=get_winter_colors(len(means))
    )

    ax.set_title("Średnia ocena poszczególnych kryteriów")
    ax.set_xlabel("Średnia ocena")
    ax.set_ylabel("Kryterium")

    finish_plot(fig, show)

    # Rozkłady ocen
    fig, ax = plt.subplots(figsize=(10, 5))

    boxplot = numeric.boxplot(ax=ax, patch_artist=True)

    for patch, color in zip(
        boxplot.patches,
        get_winter_colors(len(numeric.columns))
    ):
        patch.set_facecolor(color)

    ax.set_title("Rozkład ocen poszczególnych kryteriów")
    ax.set_ylabel("Ocena")
    ax.tick_params(axis="x", rotation=45)

    finish_plot(fig, show)

    # Korelacje
    if numeric.shape[1] > 1:
        correlation = numeric.corr()

        fig, ax = plt.subplots(figsize=(9, 8))

        image = ax.imshow(
            correlation,
            vmin=-1,
            vmax=1,
            cmap="winter"
        )

        ax.set_xticks(range(len(correlation.columns)))
        ax.set_yticks(range(len(correlation.columns)))

        ax.set_xticklabels(
            correlation.columns,
            rotation=90,
            fontsize=8
        )

        ax.set_yticklabels(
            correlation.columns,
            fontsize=8
        )

        fig.colorbar(image, ax=ax, label="Współczynnik korelacji")
        ax.set_title("Korelacje między kryteriami")

        finish_plot(fig, show)

    return description


def plot_ahp_weights(weights, show=True):
    """Display AHP weights grouped by parent criterion."""

    if isinstance(weights, str):
        weights = pd.read_csv(weights)

    weights = weights.copy()
    weights["weight"] = pd.to_numeric(weights["weight"])

    for parent, group in weights.groupby("parent_name"):
        group = group.sort_values("weight")

        fig, ax = plt.subplots(figsize=(9, 4))

        ax.barh(
            group["child_name"],
            group["weight"],
            color=get_winter_colors(len(group))
        )

        ax.set_title(f"Wagi AHP: {parent}")
        ax.set_xlabel("Waga")
        ax.set_ylabel("Kryterium")

        finish_plot(fig, show)


def generate_demographic_visualizations(survey, show=True):
    """Display demographics of the selected respondents."""

    print("\nGenerowanie wizualizacji demograficznych...")
    print(f"Liczba wybranych respondentów: {len(survey)}")

    for column in get_demographic_columns(survey):
        counts = survey[column].value_counts(dropna=False)

        print(f"\n{column}")
        print(counts)

    plot_demographics(survey, show)


# ==================================================
# MODEL COMPARISON VISUALIZATIONS
# ==================================================

def calculate_model_differences(comparison):
    """
    Calculate pairwise differences between model scenarios.

    Rows: criteria
    Columns: model scenarios
    """

    differences = {}

    columns = list(comparison.columns)

    for i, model_a in enumerate(columns):
        for model_b in columns[i + 1:]:
            differences[f"{model_a} vs {model_b}"] = (
                comparison[model_a] - comparison[model_b]
            )

    return pd.DataFrame(differences, index=comparison.index)


# def plot_model_comparison(comparison, show=True):
#     """Display comparison of model evaluation scenarios."""

#     comparison = comparison.rename(columns={
#         "System metrics + equal weights": "Analityczny",
#         "User surveys + AHP weights": "Intuicyjny",
#         "System metrics + AHP weights": "Łączony",
#     })

#     fig, ax = plt.subplots(figsize=(11, 5))

#     comparison = comparison.rename(index={
#         "Model jakości": "Łączna ocena jakości"
#     })

#     comparison.plot(
#         kind="bar",
#         ax=ax,
#         width=0.8,
#         color=get_winter_colors(len(comparison.columns))
#     )

#     # Wartości nad słupkami
#     for container in ax.containers:
#         ax.bar_label(
#             container,
#             fmt="%.2f",
#             padding=3,
#             fontsize=8
#         )

#     ax.set_title("Porównanie scenariuszy oceny modelu")
#     ax.set_xlabel("Kryterium")
#     ax.set_ylabel("Ocena jakości")
#     ax.tick_params(axis="x", rotation=30)
#     ax.legend(title="Model", fontsize=8)

#     finish_plot(fig, show)

def plot_model_comparison(comparison, show=True, individual=True):

    comparison = comparison.rename(columns={
        "System metrics + equal weights": "Analityczny",
        "User surveys + AHP weights": "Intuicyjny",
        "System metrics + AHP weights": "Łączony",
    })

    comparison = comparison.rename(index={
        "Model jakości": "Łączna ocena jakości"
    })

    # Overall comparison
    fig, ax = plt.subplots(figsize=(11, 5))

    comparison.plot(
        kind="bar",
        ax=ax,
        width=0.8,
        color=get_winter_colors(len(comparison.columns))
    )

    for container in ax.containers:
        ax.bar_label(
            container,
            fmt="%.2f",
            padding=3,
            fontsize=8
        )

    ax.set_title("Porównanie scenariuszy oceny modelu")
    ax.set_xlabel("Kryterium")
    ax.set_ylabel("Ocena jakości")
    ax.set_ylim(0, 5)
    ax.tick_params(axis="x", rotation=30)
    ax.legend(title="Model", fontsize=8)

    finish_plot(fig, show)

    # Individual model plots
    if individual:
        for model in comparison.columns:
            data = comparison[model].dropna().sort_values()

            fig, ax = plt.subplots(
                figsize=(9, max(4, len(data) * 0.4))
            )

            ax.barh(
                data.index,
                data.values,
                color=get_winter_colors(len(data))
            )

            ax.bar_label(
                ax.containers[0],
                fmt="%.2f",
                padding=3,
                fontsize=8
            )

            ax.set_title(f"Ocena modelu: {model}")
            ax.set_xlabel("Ocena jakości")
            ax.set_ylabel("Kryterium")
            ax.set_xlim(0, 5)

            finish_plot(fig, show)

def plot_model_differences(differences, show=True):
    """Display a heatmap of differences between model scenarios."""

    fig, ax = plt.subplots(figsize=(10, 5))

    image = ax.imshow(
        differences,
        aspect="auto",
        cmap="winter"
    )

    ax.set_xticks(range(len(differences.columns)))
    ax.set_yticks(range(len(differences.index)))

    ax.set_xticklabels(
        differences.columns,
        rotation=30,
        ha="right",
        fontsize=8
    )

    ax.set_yticklabels(differences.index)

    fig.colorbar(image, ax=ax, label="Różnica ocen")
    ax.set_title("Różnice między scenariuszami oceny modelu")

    finish_plot(fig, show)


def generate_model_comparison_visualizations(comparison, show=True):
    """
    Display visualizations comparing model scenarios.

    comparison must be a DataFrame:
    - rows = criteria
    - columns = model scenarios
    """

    # differences = calculate_model_differences(comparison)

    plot_model_comparison(comparison, show)

    # plot_model_differences(differences, show)

    # return differences