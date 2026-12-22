# SENTINEL MANUAL_TASKS
No manual step is needed for the local demonstration. The following inputs are optional and have not been supplied.

## MANUAL ACTION REQUIRED

Classification: NON-BLOCKING  
Task ID: DATA-01  
Current phase: 10, empirical evaluation  
What I need to do: Provide authorized annotated recordings if real accuracy estimates are required.  
Why it is required: The synthetic grid and repeated still cannot establish accuracy.  
Exact steps: Verify permission, separate scenes, annotate person boxes, local track numbers and observable events, then prepare the manifest in EVALUATION.md. Run python -m scripts.evaluate datasets/manifest.json from the environment.  
Required file or resource: Authorized recordings and exhaustive labels.  
Expected destination: datasets/manifest.json and local video paths.  
How to verify success: Inspect reports/comparison.json and the Model Evaluation page.  
What you can continue working on: All local workflows and smoke testing.  
What remains blocked: Held-out accuracy, false alarm and tracking claims.

## MANUAL ACTION REQUIRED

Classification: OPTIONAL  
Task ID: OBJ-01  
Current phase: 9, specialist research  
What I need to do: Supply a licensed model and approved benchmark only if pursuing this extension.  
Why it is required: There is no verified specialist model or benchmark in the project.  
Exact steps: Check usage terms, collect a model card, checksum, class list, labelled positive and ordinary handheld negative examples. Place them in the private directories. Retain written authorization. Keep the feature disabled pending adapter development and independent validation.  
Required file or resource: Model, licenses, class map and benchmark labels.  
Expected destination: weights/ and datasets/objects/.  
How to verify success: Reconcile the hash and class indices with the published model card and review the negative-control inventory.  
What you can continue working on: Person analysis, simulation, review and evaluation.  
What remains blocked: Specialist inference beyond the built-in knife channel and independent benchmark scores. The knife demonstration is available without this step.
