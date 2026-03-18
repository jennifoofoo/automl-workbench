# Meta Learner Modules

## Overview

This folder contains the key modules of our meta-learning system:
1. **Performance Predictor MetaLearner**
2. **Warm Starter MetaLearner**
3. **Search Space Reduction MetaLearner**

Each module serves a distinct purpose and provides specific functionalities for improving the efficiency of Data Dancer

## **Performance Predictor MetaLearner**

### **Description**

The **Performance Predictor MetaLearner** module is responsible for predicting the performance of candidates using a surrogate model based on historical evaluation data. This approach helps in selecting the best candidates without evaluating every possible candidate, optimizing the process by using past performance data.

### **Key Features**
- Trains a surrogate model (e.g., `GradientBoostingRegressor`) using historical data.
- Uses the surrogate model to predict the performance of new candidates.
- Extracts numerical and categorical features from candidate descriptions.
- Uses meta-features from datasets to improve prediction accuracy.

### **Key Methods**
- `setUp(request: SetUpRequest, context=None) -> SuccessReport`: Initializes configurations.
- `request_candidates(number_of_candidates)`: Requests candidates from the optimizer.
- `evaluate_candidates(candidates)`: Sends candidates to the evaluator for performance testing.
- `perform_initial_evaluations()`: Evaluates candidates initially to gather data for training the surrogate model.
- `store_training_data(evaluation_report)`: Stores data from the evaluations for model training.
- `train_surrogate_model()`: Trains the surrogate model using the collected training data.
- `getPredictedEvaluation(request: Candidates, context=None) -> EvaluationReport`: Predicts the performance of candidates and evaluates them to store the predicted and actual performance.
- `combine_features()`: Combines numerical and categorical features for the surrogate model.

---

## **Warm Starter MetaLearner**

### **Description**

The **Warm Starter MetaLearner** generates warm-starting candidates based on historical performance data from similar datasets. This technique aims to accelerate the optimization process by starting from promising candidates, saving both time and computational resources.

### **WarmStartingService**

This is the **base service** for warm-starting functionality, providing shared methods for managing components, hyperparameters, and candidate evaluation. It defines the fundamental operations, which are extended by the **BasicWarmStarter**.

#### **Key Features**
- Manages components and retrieves relevant runs based on historical performance.
- Cleans and parses hyperparameters for candidate generation.
- Handles candidate evaluation and generation.

#### **Key Methods in WarmStartingService**
- `getWarmstartingCandidates(request: CandidateRequest, context=None) -> EvaluationReport`: Abstract method for retrieving warm-start candidates.
- `contains_component(flow, components)`: Checks if a component exists in a flow.
- `resolve_label_to_components(searchspace, label)`: Maps a label to components in the search space.
- `clean_hyperparameters(hyperparameter_sets)`: Cleans hyperparameter sets to ensure uniqueness.
- `parse_to_component_instance(hyperparameter_set, components_with_label, max_instances=None)`: Parses hyperparameters into component instances.
- `get_component_details(hyperparameter_set)`: Retrieves component names from OpenML.
- `get_runs_for_task_with_components(components, task_id)`: Retrieves OpenML runs that contain specified components.
- `get_best_parameter_settings_from_runs(runs, metric='predictive_accuracy', num_candidates=12)`: Extracts the best parameter settings from runs.
- `generate_candidates(hyperparameter_set, components_with_label)`: Generates candidate instances based on the hyperparameters.
- `evaluate_candidates(candidates)`: Sends candidates for evaluation and returns the result.

### **BasicWarmStarter**

The **BasicWarmStarter** extends the `WarmStartingService` to provide concrete functionality for generating warm-starting candidates. It uses similar datasets and their historical performance to kickstart the optimization process.

#### **Key Features**
- Finds similar datasets and retrieves their best-performing hyperparameters.
- Distributes the candidate generation process across multiple datasets.
- Evaluates generated candidates and logs the evaluation report.

#### **Key Methods in BasicWarmStarter**
- `getWarmstartingCandidates(request: CandidateRequest, context=None) -> EvaluationReport`: Retrieves warm-start candidates, evaluates them, and logs the report.
- `get_similar_datasets_and_components()`: Fetches similar datasets and resolves components based on the label.
- `distribute_candidates_across_datasets(similar_datasets, components_with_label, num_candidates_needed)`: Distributes the candidate search across datasets and retrieves hyperparameters.
- `generate_candidates(hyperparameter_set, components_with_label)`: Generates candidates using hyperparameters and components.
- `evaluate_candidates(candidates)`: Evaluates the candidates generated from hyperparameters.

---

## **Search Space Reduction MetaLearner**

### **Description**

The **Search Space Reduction MetaLearner** reduces the search space by selecting the most relevant components based on their historical performance. This approach narrows down the search space to promising candidates, making the optimization process faster and more efficient.

### **Key Features**
- Evaluates components' performance and selects the best ones.
- Reduces the search space by focusing on top-performing components.
- Uses historical performance data from similar datasets to guide the reduction process.

### **Key Methods**
- `setUp(request: SetUpRequest, context=None) -> SuccessReport`: Initializes configurations for search space reduction.
- `getReducedSearchSpace(request: SearchSpaceRequest, context=None) -> SearchSpace`: Reduces the search space by selecting top components.
- `reduce_search_space(search_space, similar_datasets, k=5, keep_components_without_performance=True)`: Reduces the search space by selecting top-k components from each dataset.
- `evaluate_components_for_dataset(search_space, dataset_id)`: Evaluates components for a given dataset.
- `select_top_k_components(component_performances, k)`: Selects the top-k components based on performance.
- `get_component_performance(component, dataset_ids)`: Retrieves performance of the component for given datasets.
