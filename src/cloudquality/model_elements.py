from abc import ABC, abstractmethod
from dataclasses import dataclass
import warnings
import csv
from typing import Any, Dict, List, Optional


# --- Strategy Interfaces ---

class AggregationStrategy(ABC):
    @abstractmethod
    def aggregate(self, scores: List[float], weights: Optional[List[float]] = None) -> float:
        pass


class SimpleAverageStrategy(AggregationStrategy):
    def aggregate(self, scores: List[float], weights: Optional[List[float]] = None) -> float:
        return sum(scores) / len(scores) if scores else 0.0


class WeightedAverageStrategy(AggregationStrategy):
    def aggregate(self, scores: List[float], weights: Optional[List[float]] = None) -> float:
        if not scores:
            return 0.0
        w = weights if (weights and len(weights) == len(scores)) else [1.0] * len(scores)
        return sum(s * weight for s, weight in zip(scores, w)) / sum(w)


class TransformationStrategy(ABC):
    @abstractmethod
    def evaluate(self, raw_input: Any) -> float:
        pass


# --- Scenario Definition ---

@dataclass
class EvaluationScenario:
    """Represents a calculation scenario combining an aggregation strategy and input mode flag."""
    name: str
    aggregation_strategy: AggregationStrategy
    is_direct: bool = False
    use_expert_weights: bool = False


# Standard Built-In Scenarios
DEFAULT_SCENARIOS = [
    EvaluationScenario("Scenario 1 (Empirical data + Expert weights)", WeightedAverageStrategy(), is_direct=False, use_expert_weights = True),
    EvaluationScenario("Scenario 2 (Intuitive data + AHP eights)", WeightedAverageStrategy(), is_direct=True, use_expert_weights = False),
    EvaluationScenario("Scenario 3 (Empirical data + AHP weights)", WeightedAverageStrategy(), is_direct=False, use_expert_weights = False),
]


# --- Core Model Elements ---



class ModelElement(ABC):
    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def calculate_score(self, context: Dict[str, Any], scenario: EvaluationScenario) -> float:
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Exports the live element state into schema dictionary format."""
        pass


class ProcedureElement(ModelElement):
    def __init__(self, name: str, default_strategy: TransformationStrategy, strategy_name: str = "custom"):
        super().__init__(name)
        self.default_strategy = default_strategy
        self.strategy_name = strategy_name

    def calculate_score(self, context: Dict[str, Any], scenario: EvaluationScenario) -> float:
        if scenario.is_direct:
            quality_metrics = context.get("quality_metric_inputs", {})
            if self.name not in quality_metrics:
                raise KeyError(f"Missing quality metric input for procedure: '{self.name}'")
            val = quality_metrics[self.name]
            
            if isinstance(val, (int, float)):
                scores = [float(val)]
            elif isinstance(val, (list, tuple)):
                if not val:
                    raise ValueError(f"Quality metric list for procedure '{self.name}' cannot be empty.")
                scores = [float(x) for x in val]
            else:
                raise TypeError(f"Invalid input type for quality metric '{self.name}': {type(val)}")
            

            return sum(scores) / len(scores)
        else:
            procedure_inputs = context.get("procedure_inputs", {})
            if self.name not in procedure_inputs:
                raise KeyError(f"Missing raw procedure input for procedure: '{self.name}'")
            return self.default_strategy.evaluate(procedure_inputs[self.name])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "type": "procedure",
            "strategy": self.strategy_name
        }


class CompositeElement(ModelElement):
    def __init__(
        self, 
        name: str, 
        subelements: Optional[List[ModelElement]] = None,
        expert_weights: Optional[List[float]] = None
    ):
        super().__init__(name)
        self.subelements = subelements or []

        if expert_weights is None:
            self.expert_weights = {child.name: 1.0 for child in self.subelements}
        else:
            self.expert_weights = expert_weights

    def calculate_score(self, context: Dict[str, Any], scenario: EvaluationScenario) -> float:
        if not self.subelements:
            return 0.0

        child_scores = [child.calculate_score(context, scenario) for child in self.subelements]
        if scenario.use_expert_weights:
            raw_weights = self.expert_weights
        else:
            raw_weights = context.get("weights", {}).get(self.name) or self.expert_weights
        
        if isinstance(raw_weights, dict):
            weights = []
            for child in self.subelements:
                if child.name not in raw_weights:
                    raise KeyError(
                        f"Missing weight assignment for child '{child.name}' in composite '{self.name}'. "
                        f"Specified weights: {list(raw_weights.keys())}"
                    )
                weights.append(float(raw_weights[child.name]))
                
        elif isinstance(raw_weights, (list, tuple)):
            if len(raw_weights) != len(self.subelements):
                raise ValueError(
                    f"Weight count mismatch in '{self.name}': expected {len(self.subelements)} "
                    f"weights for children {[c.name for c in self.subelements]}, got {len(raw_weights)}."
                )
            weights = [float(w) for w in raw_weights]
            
        else:
            weights = [1.0] * len(self.subelements)
        
        return scenario.aggregation_strategy.aggregate(child_scores, weights)

    def find_element(self, name: str) -> Optional[ModelElement]:
        """Recursively finds an element by name in the tree."""
        if self.name == name:
            return self
        for child in self.subelements:
            if child.name == name:
                return child
            if isinstance(child, CompositeElement):
                found = child.find_element(name)
                if found:
                    return found
        return None

    def add_subelement(self, element: ModelElement, default_weight: float = 1.0) -> None:
        """Adds a child node and keeps weights synchronized."""
        self.subelements.append(element)
        self.expert_weights.append(default_weight)

    def remove_subelement(self, name: str, raise_error: bool = False) -> bool:
        """Removes a child node by name and cleans up its corresponding weight."""
        for i, child in enumerate(self.subelements):
            if child.name == name:
                self.subelements.pop(i)
                self.expert_weights.pop(i)
                return True

        msg = f"Cannot remove subelement '{name}': Not found in composite '{self.name}'."
        if raise_error:
            raise KeyError(msg)
        else:
            warnings.warn(msg, UserWarning)
            return False

    def to_dict(self) -> Dict[str, Any]:
        """Recursively exports the live tree into dictionary format."""
        return {
            "name": self.name,
            "type": "composite",
            "expert_weights": list(self.expert_weights),
            "subelements": [child.to_dict() for child in self.subelements]
        }


# --- Standard Library Transformation Rules ---

class DostepnoscUslugiTransformation(TransformationStrategy):
    """Input: percentage value of Dostępność Usługi"""
    def evaluate(self, raw_input: Any) -> float:
        if not isinstance(raw_input, (int, float)):
            raise TypeError(f"Invalid input for DostepnoscUslugiTransformation: {type(raw_input)}")
            
        if raw_input < 0.95: return 1.0
        elif raw_input < 0.99: return 2.0
        elif raw_input < 0.999: return 3.0
        elif raw_input < 0.9999: return 4.0
        else: return 5.0

class OcenazListyTransformation(TransformationStrategy):
    """Input: List of scores from 0 to 1 
    1 means the condition (for example functionality working) is met, 0 means it is not met"""
    def evaluate(self, raw_input: Any) -> float:
        if isinstance(raw_input, (int, float)):
            values = [raw_input]
        elif isinstance(raw_input, (list, tuple)) and raw_input:
            if not all(isinstance(x, (int, float)) for x in raw_input):
                raise TypeError(f"Invalid input type for OcenazListyTransformation: {type(raw_input)}")
            values = raw_input
        else:
            raise TypeError(f"Invalid input type for OcenazListyTransformation: {type(raw_input)}")

        cut_values = [max(0.0, min(1.0, val)) for val in values]
        
        return 1+4*sum(cut_values)/len(cut_values)

class LiczbaKrokowTransformation(TransformationStrategy):
    """Input: List of steps needed to make each task"""
    def evaluate(self, raw_input: Any) -> float:
        if isinstance(raw_input, (int, float)):
            values = [raw_input]
        elif isinstance(raw_input, (list, tuple)) and raw_input:
            if not all(isinstance(x, (int, float)) for x in raw_input):
                raise TypeError(f"Invalid input type for LiczbaKrokowTransformation: {type(raw_input)}")
            values = raw_input
        else:
            raise TypeError(f"Invalid input type for LiczbaKrokowTransformation: {type(raw_input)}")

        score_values = [1 if val <= 0 or val >= 12 
                        else 2 if val >= 10 
                        else 3 if val >= 7 
                        else 4 if val >= 4 
                        else 5 for val in values]
    
        return sum(score_values)/len(score_values)


class SredniCzasReakcjiTransformation(TransformationStrategy):
    """Input: 2 values - first is number of tasks completed, second is number of all tasks"""
    def evaluate(self, raw_input: Any) -> float:
        if isinstance(raw_input, (int, float)):
            values = [raw_input]
        elif isinstance(raw_input, (list, tuple)):
            values = list(raw_input)
        else:
            raise TypeError(f"Invalid input for SredniCzasReakcjiTransformation: {type(raw_input)}")

        score_values = []
        for x in values:
            if x is None:
                score_values.append(5.0)
            else:
                val = float(x)
                score_values.append(
                    5.0 if val <= 1
                    else 4.0 if val <= 2
                    else 3.0 if val <= 5
                    else 2.0 if val <= 10
                    else 1.0
                )

        return sum(score_values)/len(score_values)


class SukcesZadaniaTransformation(TransformationStrategy):
    """Input: List of average time each task takes. If the input is None it is assumed that score is maximum"""
    def evaluate(self, raw_input: Any) -> float:
        if not isinstance(raw_input, (list, tuple)) or len(raw_input) != 2:
            raise ValueError(f"Invalid input type for SukcesZadaniaTransformation: {type(raw_input)}")

        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in raw_input):
            raise ValueError(f"Invalid input type for SukcesZadaniaTransformation: {type(raw_input)}")

        completed, total = raw_input
        if total <= 0:
            raise ValueError("Total number of tasks must be greater than 0.")

        return 1 + 4*(completed/total)

class OcenyEkspertowTransformation(TransformationStrategy):
    def evaluate(self, raw_input: Any) -> float:
        if not isinstance(raw_input, (list, tuple)) or not raw_input:
            raise TypeError("Input must be a non-empty list of research studies.")

        research_averages = []

        for item in raw_input:
            if isinstance(item, (int, float)):
                research_averages.append(item)
            elif isinstance(item, (list, tuple)) and item:
                clean_scores = [
                    x for x in item if isinstance(x, (int, float))
                ]
                if clean_scores:
                    research_averages.append(sum(clean_scores) / len(clean_scores))

        if not research_averages:
            raise ValueError("No valid expert ratings found in the provided research studies.")

        return sum(research_averages) / len(research_averages)


# --- Strategy Registry ---
TRANSFORMATION_REGISTRY: Dict[str, TransformationStrategy] = {
    "dostepnosc_uslugi": DostepnoscUslugiTransformation(),
    "ocena_z_listy": OcenazListyTransformation(),
    "oceny_ekspertow": OcenyEkspertowTransformation(),
    "sredni_czas_reakcji": SredniCzasReakcjiTransformation(),
    "liczba_krokow": LiczbaKrokowTransformation(),
    "sukces_zadania": SukcesZadaniaTransformation()
}

def register_transformation(name: str, strategy: TransformationStrategy) -> None:
    """Allows users to register custom transformation rules at runtime."""
    TRANSFORMATION_REGISTRY[name] = strategy


# --- Pre-packaged Model Factory ---
def build_model_from_dict(node_def: Dict[str, Any]) -> ModelElement:
    """Recursively builds a ModelElement tree from a dictionary/JSON schema."""
    node_type = node_def.get("type")
    name = node_def.get("name")

    if not name or not node_type:
        raise ValueError(f"Model node definition must contain 'name' and 'type': {node_def}")

    # CASE A: Leaf Procedure Element
    if node_type == "procedure":
        strategy_name = node_def.get("strategy")
        if strategy_name not in TRANSFORMATION_REGISTRY:
            raise ValueError(
                f"Unknown transformation strategy: '{strategy_name}' for procedure '{name}'. "
                f"Available strategies: {list(TRANSFORMATION_REGISTRY.keys())}"
            )
        strategy = TRANSFORMATION_REGISTRY[strategy_name]
        return ProcedureElement(name=name, default_strategy=strategy)

    # CASE B: Composite Node Element
    elif node_type == "composite":
        raw_children = node_def.get("subelements", [])
        children = [build_model_from_dict(child) for child in raw_children]
        expert_weights = node_def.get("expert_weights")
        return CompositeElement(name=name, subelements=children, expert_weights=expert_weights)

    else:
        raise ValueError(f"Unknown model node type: '{node_type}' in node '{name}'")
    

STANDARD_MODEL_SCHEMA = {
    "name": "Model jakości",
    "type": "composite",
    "expert_weights": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
    "subelements": [
        {
            "name": "Funkcjonalność",
            "type": "composite",
            "expert_weights": [1.0, 1.0],
            "subelements": [
                {
                    "name": "Kompletność funkcjonalna",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Pokrycie funkcjonalne",
                            "type": "procedure",
                            "strategy": "ocena_z_listy"
                        }
                    ]
                },
                {
                    "name": "Poprawność funkcjonalna",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Poprawność funkcjonalna metryka",
                            "type": "procedure",
                            "strategy": "ocena_z_listy"
                        }
                    ]
                }
            ]
        },
        {
            "name": "Wydajność",
            "type": "composite",
            "expert_weights": [1.0, 1.0],
            "subelements": [
                {
                    "name": "Wydajność czasowa",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Prawidłowy czas reakcji",
                            "type": "procedure",
                            "strategy": "sredni_czas_reakcji"
                        }
                    ]
                },
                {
                    "name": "Efektywność interakcji",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Liczba kroków",
                            "type": "procedure",
                            "strategy": "liczba_krokow"
                        }
                    ]
                }
            ]
        },
        {
            "name": "Satysfakcja",
            "type": "composite",
            "expert_weights": [1.0, 1.0, 1.0, 1.0],
            "subelements": [
                {
                    "name": "Łatwość użycia",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Sukces zadania użytkownika",
                            "type": "procedure",
                            "strategy": "sukces_zadania"
                        }
                    ]
                },
                {
                    "name": "Zrozumiałość",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Możliwość monitorowania",
                            "type": "composite",
                            "expert_weights": [1.0],
                            "subelements": [
                                {
                                    "name": "Heurystyka 1",
                                    "type": "procedure",
                                    "strategy": "oceny_ekspertow"
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "Łatwość opanowania usługi",
                    "type": "composite",
                    "expert_weights": [1.0, 1.0],
                    "subelements": [
                        {
                            "name": "Samoopis interfejsu użytkownika",
                            "type": "composite",
                            "expert_weights": [1.0, 1.0],
                            "subelements": [
                                {
                                    "name": "Heurystyka 2",
                                    "type": "procedure",
                                    "strategy": "oceny_ekspertow"
                                },
                                {
                                    "name": "Heurystyka 4",
                                    "type": "procedure",
                                    "strategy": "oceny_ekspertow"
                                }
                            ]
                        },
                        {
                            "name": "Ustawienie wartości domyślnych",
                            "type": "composite",
                            "expert_weights": [1.0],
                            "subelements": [
                                {
                                    "name": "Heurystyka 6",
                                    "type": "procedure",
                                    "strategy": "oceny_ekspertow"
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "Odporność na błędy użytkownika",
                    "type": "composite",
                    "expert_weights": [1.0, 1.0],
                    "subelements": [
                        {
                            "name": "Możliwość anulowania działań",
                            "type": "composite",
                            "expert_weights": [1.0],
                            "subelements": [
                                {
                                    "name": "Heurystyka 3",
                                    "type": "procedure",
                                    "strategy": "oceny_ekspertow"
                                }
                            ]
                        },
                        {
                            "name": "Ochrona przed błędami użytkownika",
                            "type": "composite",
                            "expert_weights": [1.0],
                            "subelements": [
                                {
                                    "name": "Heurystyka 5",
                                    "type": "procedure",
                                    "strategy": "oceny_ekspertow"
                                }
                            ]
                        }
                    ]
                },
            ]
        },
        {
            "name": "Wiarygodność",
            "type": "composite",
            "expert_weights": [1.0],
            "subelements": [
                {
                    "name": "Niezawodność",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Dostępność usługi",
                            "type": "procedure",
                            "strategy": "dostepnosc_uslugi"
                        }
                    ]
                },
            ]
        },
        {
            "name": "Elastyczność",
            "type": "composite",
            "expert_weights": [1.0, 1.0],
            "subelements": [
                {
                    "name": "Integracyjność",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Zgodność formatów danych",
                            "type": "procedure",
                            "strategy": "ocena_z_listy"
                        }
                    ]
                },
                {
                    "name": "Konfigurowalność",
                    "type": "composite",
                    "expert_weights": [1.0, 1.0],
                    "subelements": [
                        {
                            "name": "Funkcjonalna możliwość personalizacji",
                            "type": "procedure",
                            "strategy": "ocena_z_listy"
                        },
                        {
                            "name": "Konfigurowalność interfejsu użytkownika",
                            "type": "procedure",
                            "strategy": "ocena_z_listy"
                        }
                    ]
                }
            ]
        },
        {
            "name": "Ochrona",
            "type": "composite",
            "expert_weights": [1.0],
            "subelements": [
                {
                    "name": "Poufność",
                    "type": "composite",
                    "expert_weights": [1.0],
                    "subelements": [
                        {
                            "name": "Kontrola dostępu",
                            "type": "procedure",
                            "strategy": "ocena_z_listy"
                        }
                    ]
                },
            ]
        },
    ]
}

def load_standard_quality_schema() -> Dict[str, Any]:
    """Returns a deep copy of the standard model dictionary structure."""
    import copy
    return copy.deepcopy(STANDARD_MODEL_SCHEMA)

def load_standard_quality_model() -> CompositeElement:
    """Loads and builds the default model from schema."""
    return build_model_from_dict(STANDARD_MODEL_SCHEMA)


# --- Library Execution Helper ---

def collect_node_scores(
    element: ModelElement,
    context: Dict[str, Any],
    scenarios: List[EvaluationScenario],
    current_depth: int,
    max_depth: int
) -> Dict[str, Any]:
    """
    Recursively collects evaluation results for an element and its subelements
    up to max_depth.
    """
    node_results = {
        "name": element.name,
        "type": "composite" if isinstance(element, CompositeElement) else "procedure",
        "scores": {
            scenario.name: element.calculate_score(context, scenario)
            for scenario in scenarios
        }
    }

    if isinstance(element, CompositeElement) and current_depth < max_depth and element.subelements:
        node_results["subelements"] = [
            collect_node_scores(child, context, scenarios, current_depth + 1, max_depth)
            for child in element.subelements
        ]

    return node_results


def evaluate(
    model: ModelElement, 
    context: Dict[str, Any], 
    custom_scenarios: Optional[List[EvaluationScenario]] = None,
    depth: int = 1
) -> Dict[str, Any]:
    """
    Evaluates the model across scenarios up to the specified structural depth.
    - depth=1: Root scores only
    - depth=2: Root + Level 1 children
    - depth=3+: Deeper sub-trees / leaves
    """
    scenarios_to_run = list(DEFAULT_SCENARIOS)
    if custom_scenarios:
        scenarios_to_run.extend(custom_scenarios)

    return collect_node_scores(model, context, scenarios_to_run, current_depth=1, max_depth=depth)


def print_evaluation_results(result_node: Dict[str, Any], indent_level: int = 0) -> None:
    """Pretty prints evaluation results hierarchically based on depth."""
    indent = "  " * indent_level
    prefix = "└── " if indent_level > 0 else ""
    
    print(f"{indent}{prefix}[{result_node['name']}] ({result_node['type']})")
    for scenario_name, score in result_node["scores"].items():
        print(f"{indent}    │  {scenario_name}: {score:.2f}")

    if "subelements" in result_node:
        print(f"{indent}    │")
        for child_node in result_node["subelements"]:
            print_evaluation_results(child_node, indent_level + 1)


#---------Loading Input---------------
def load_quality_metrics_from_csv(file_path: str) -> Dict[str, List[float]]:
    """
    Parses a CSV where headers are procedure names and rows are respondent entries.
    Filters out empty, 'None', or invalid values automatically.
    """
    quality_metrics: Dict[str, List[float]] = {}

    with open(file_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        
        if reader.fieldnames:
            for header in reader.fieldnames:
                clean_header = header.strip()
                if clean_header:
                    quality_metrics[clean_header] = []

        for row in reader:
            for col_name, val in row.items():
                if not col_name:
                    continue
                col_name = col_name.strip()
                
                if val is None:
                    continue
                val_str = str(val).strip().strip('"\'')
                if val_str == "" or val_str.lower() in ("none", "null", "nan", "n/a"):
                    continue

                try:
                    score = float(val_str)
                    quality_metrics[col_name].append(score)
                except ValueError:
                    pass

    return quality_metrics


def _parse_token(token: str) -> Any:
    """Converts a single scalar token into float, int, None, or string."""
    cleaned = token.strip()
    if cleaned == "" or cleaned.lower() in ("none", "null", "nan", "n/a"):
        return None
    try:
        return float(cleaned) if "." in cleaned else int(cleaned)
    except ValueError:
        return cleaned
    

def _parse_cell(cell_str: str) -> Any:
    """Converts a CSV text cell into a number (int/float) or a list of floats."""
    cleaned = cell_str.strip()

    if cleaned.startswith("[") and cleaned.endswith("]"):
        inner = cleaned[1:-1].strip()
        if not inner:
            return []
        return [_parse_token(x) for x in inner.split(",")]

    return _parse_token(cleaned)

    
def load_procedure_inputs_from_csv(file_path: str, delimiter: str = ";") -> Dict[str, Any]:
    """
    Parses a semicolon-separated CSV for raw procedure measurements.
    - 1 value column: parses as a single scalar or 1D list (e.g. 0.98 or [1, 0, 1])
    - Multiple value columns: parses as a 2D list of studies (e.g. [[4.0, 5.0], [3.0, 4.0]])
    """
    procedure_inputs: Dict[str, Any] = {}

    with open(file_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.reader(f, delimiter=delimiter)
        header = next(reader, None) 

        for row in reader:
            if not row or not row[0].strip():
                continue

            proc_name = row[0].strip()
            raw_cells = [cell.strip() for cell in row[1:] if cell.strip()]

            if not raw_cells:
                continue

            if len(raw_cells) == 1:
                procedure_inputs[proc_name] = _parse_cell(raw_cells[0])
            else:
                procedure_inputs[proc_name] = [_parse_cell(cell) for cell in raw_cells]

    return procedure_inputs


def load_weights_from_csv(file_path: str) -> Dict[str, Dict[str, float]]:
    """
    Parses a long-format CSV (parent_name, child_name, weight).
    Returns a dictionary mapping each composite node to a dict of child weights.
    """
    weights: Dict[str, Dict[str, float]] = {}

    with open(file_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parent = row["parent_name"].strip()
            child = row["child_name"].strip()

            ##### fixing an error
            weight_text = row["weight"].strip()

            if not weight_text:
                continue

            weight_val = float(weight_text)
            #####

            if parent not in weights:
                weights[parent] = {}
            weights[parent][child] = weight_val

    return weights


def build_payload_from_files(
    quality_metrics_csv: str = None,
    procedure_inputs_csv: str = None,
    weights_csv: str = None
) -> Dict[str, Any]:
    """Helper that converts all 3 input CSV files into a unified execution payload."""
    payload = {}
    
    if quality_metrics_csv:
        payload["quality_metric_inputs"] = load_quality_metrics_from_csv(quality_metrics_csv)
    if procedure_inputs_csv:
        payload["procedure_inputs"] = load_procedure_inputs_from_csv(procedure_inputs_csv)
    if weights_csv:
        payload["weights"] = load_weights_from_csv(weights_csv)

    return payload


def apply_expert_weights(
    model: ModelElement,
    expert_weights: Union[str, Dict[str, Dict[str, float]]]
) -> None:
    """Recursively updates expert_weights list in-place by matching child names to their index."""
    if isinstance(expert_weights, str):
        expert_weights = load_weights_from_csv(expert_weights)

    if isinstance(model, CompositeElement):
        if model.name in expert_weights:
            node_overrides = expert_weights[model.name]

            if not isinstance(model.expert_weights, list):
                model.expert_weights = [1.0] * len(model.subelements)

            for i, child in enumerate(model.subelements):
                if child.name in node_overrides:
                    model.expert_weights[i] = float(node_overrides[child.name])

        for child in model.subelements:
            apply_expert_weights(child, expert_weights)
