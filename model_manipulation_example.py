from cloudquality.model_elements import load_standard_quality_model, evaluate, register_transformation, load_weights_from_csv
from cloudquality.model_elements import build_payload_from_files, print_evaluation_results, apply_expert_weights
from cloudquality.model_elements import build_model_from_dict
from cloudquality.model_elements import AggregationStrategy, EvaluationScenario, TransformationStrategy
from cloudquality.model_elements import CompositeElement, ProcedureElement



#1. registering custom transformation rule (optional)
class ResponsywnośćTransformation(TransformationStrategy):
    def evaluate(self, raw_input: Any) -> float:
        ms = float(raw_input)
        return 5.0 if ms < 100 else (3.0 if ms < 500 else 1.0)

register_transformation("responsywność_rule", ResponsywnośćTransformation())


# 2. loading model exemplary model instance or creating it from scratch
#model = load_standard_quality_model()

dict = {
    "name": "Model jakości",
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
                    "strategy": "dostepnosc_uslugi",
                }
            ]
        }
    ]
}
model = build_model_from_dict(dict)

print("--- INITIAL LIVE MODEL SCHEMA ---")
print(model.to_dict())


# 3. modifying tree nodes (optional)
niezawodnosc_node = model.find_element("Niezawodność")

if isinstance(niezawodnosc_node, CompositeElement):
    # Attempting to remove non-existent node now issues a warning!
    niezawodnosc_node.remove_subelement("Direct User Score")
    
    # Adding responsywność updates subelements and appends 1 matching weight (0.4)
    new_proc = ProcedureElement("Responsywność", ResponsywnośćTransformation(), strategy_name="responsywność_rule")
    niezawodnosc_node.add_subelement(new_proc, default_weight=0.4)

print("\n--- UPDATED LIVE MODEL SCHEMA ---")
print(model.to_dict())



# 4. Providing input

# This is how the required json looks like
user_payload = {
    "procedure_inputs": {
        "Dostępność usługi": 0.98,
        "Responsywność": 400
    },
    "quality_metric_inputs": {
        "Dostępność usługi": [4.0, 3.0],
        "Responsywność": 3.0
    },
    "weights": {
        "Niezawodność": {
            "Dostępność usługi": 0.6,
            "Responsywność": 0.4
        },
        "Model jakości": {
            "Niezawodność": 1.0
        }
    }
}

#but json can be also created from csv file input
# user_payload = build_payload_from_files(
#     quality_metrics_csv="user_surveys.csv",
#     procedure_inputs_csv="system_metrics.csv",
#     weights_csv="weights.csv"
# )

#applying expert weights (not all of them have to present, in that case default values are used)
apply_expert_weights(model, load_weights_from_csv("expert_weights_example.csv"))

print("\n--- UPDATED WEIGHTS ---")
print(model.to_dict())


# 5. Creating evaluation scenario (optional)
class MinimumScoreStrategy(AggregationStrategy):
    def aggregate(self, scores: List[float], weights: Optional[List[float]] = None) -> float:
        return min(scores) if scores else 0.0

custom_scenario = EvaluationScenario(
    name="Scenario 4 (Intuitive data + Minimum Bottleneck)",
    aggregation_strategy=MinimumScoreStrategy(),
    is_direct=True
)


# 6. Evaluating the model
results = evaluate(model, user_payload, custom_scenarios=[custom_scenario], depth = 3)
#results = evaluate(model, user_payload, custom_scenarios=[], depth = 3)

# print("\n--- EVALUATION RESULTS ---")
# print(results)
print("\n--- PRETTY EVALUATION RESULTS ---")
print_evaluation_results(results)
# 
# for scenario, score in results.items():
#     print(f"{scenario}: {score:.2f}")