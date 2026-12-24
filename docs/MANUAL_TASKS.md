# SENTINEL MANUAL_TASKS
No manual step is needed for the local demonstration. The following inputs are optional and have not been supplied.

## MANUAL ACTION REQUIRED

Classification: NON-BLOCKING  
Task ID: DATA-01  
Current phase: V1.3 independent evaluation<br>
What I need to do: Supply authorized, independently labelled recordings from unseen scenes.<br>
Why it is required: Current CAVIAR event references share rules and sites with development.<br>
Exact steps: Keep files local. Group by recording session, label each event by region, type and video time, and include fully reviewed clips with no events. Follow docs/EVALUATION.md.<br>
Required file or resource: Recordings, region coordinates and exhaustive human labels.<br>
Expected destination: datasets/manifest.json and datasets/independent/<br>
How to verify success: The selected configuration runs once through scripts.final13 and creates reports/v13/final.json.<br>
What you can continue working on: Local development, regression tests and demonstrations.<br>
What remains blocked: Independent verification of 70% event precision, recall and F1.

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
