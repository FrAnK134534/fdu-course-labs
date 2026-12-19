# Fudan Course Labs

Selected machine learning, image processing, container deployment and control simulation exercises.

## Lab index

| Area | Files and prerequisites |
| --- | --- |
| Machine learning | `machine-learning/` contains logistic regression, SVM and a gemstone CNN notebook. The classifiers import the external course helper `fea.py`, which was missing from the source folder. |
| Image processing | `image-processing/` contains four notebooks on image operations, color transformations, filtering and histograms. Supply the exercise images before running them. |
| Container deployment | `containers/compose/` contains a small book API and PostgreSQL setup. `containers/minikube/` contains a Python service and Kubernetes manifests. |
| Control simulation | `control/thermostat/` and `control/agv/` contain Ptolemy II models and experiment scripts. The AGV lab compares a finite-state controller with pure pursuit. |

## Setup notes

Each directory is independent. Notebook outputs and local machine metadata are removed. Course datasets and software installers are external.

For Compose, set `LAB_DB_PASSWORD` locally using the example file in the Compose directory. For the control labs, install a JDK and Ptolemy II and set `PTII` to the folder containing `vergil_l4j.jar`. Run each lab's scripts from its own directory. The submitted model XML files are included alongside the model generators.
