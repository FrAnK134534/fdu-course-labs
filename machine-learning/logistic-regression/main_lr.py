import os
import argparse
import numpy as np
import pandas as pd

from sklearn.preprocessing import label_binarize
from fea import feature_extraction
from sklearn.linear_model import LogisticRegression
from Bio.PDB import PDBParser


class LRModel:
    # todo:
    """
        Initialize Logistic Regression (from sklearn) model.

    """

    """
        Train the Logistic Regression model.

        Parameters:
        - train_data (array-like): Training data.
        - train_targets (array-like): Target values for the training data.
    """

    """
        Evaluate the performance of the Logistic Regression model.

        Parameters:
        - data (array-like): Data to be evaluated.
        - targets (array-like): True target values corresponding to the data.

        Returns:
        - float: Accuracy score of the model on the given data.
    """

    def __init__(self):
        self.model = LogisticRegression(C = 0.1 , solver='newton-cg', max_iter=10000)

    def train(self, train_data, train_targets):
        self.model.fit(train_data, train_targets)

    def evaluate(self, data, targets):
        return self.model.score(data, targets)


class LRFromScratch:
    # todo:
    def __init__(self, learning_rate=0.001, num_iterations=1000):
        self.learning_rate = learning_rate
        self.num_iterations = num_iterations
        self.weights = None
        self.bias = None

    def train(self, train_data, train_targets):
        num_samples, num_features = train_data.shape
        self.weights = np.zeros(num_features)
        self.bias = 0

        for _ in range(self.num_iterations):
            output = np.dot(train_data, self.weights) + self.bias
            predictions = self._sigmoid(output)

            dw = (1 / num_samples) * np.dot(train_data.T, (predictions - train_targets))
            db = (1 / num_samples) * np.sum(predictions - train_targets)

            self.weights -= self.learning_rate * dw
            self.bias -= self.learning_rate * db

    def predict_proba(self, data):
        linear_model = np.dot(data, self.weights) + self.bias
        predictions = self._sigmoid(linear_model)
        return predictions

    def evaluate(self, data, targets):
        predictions = self.predict_proba(data)
        accuracy = np.mean((predictions > 0.5) == targets)
        return accuracy

    def _sigmoid(self, x):
        x = np.clip(x, -709, 709)
        return 1 / (1 + np.exp(-x))


def data_preprocess(args):
    if args.ent:
        diagrams = feature_extraction()[0]
    else:
        diagrams = np.load('./data/diagrams.npy')
    cast = pd.read_table('./data/SCOP40mini_sequence_minidatabase_19.cast')
    cast.columns.values[0] = 'protein'

    data_list = []
    target_list = []
    for task in range(1, 56):  # Assuming only one task for now
        task_col = cast.iloc[:, task]
      
        ## todo: Try to load data/target

        ## 对于每一列的数据，1作为训练正例，2作为训练负例，3作为测试正例，4作为测试负例
        train_data = []
        train_targets = []
        test_data = []
        test_targets = []
        for i in range(len(task_col)):
            if task_col[i] == 1:
                train_data.append(diagrams[i])
                train_targets.append(1)
            elif task_col[i] == 2:
                train_data.append(diagrams[i])
                train_targets.append(0)
            elif task_col[i] == 3:
                test_data.append(diagrams[i])
                test_targets.append(1)
            elif task_col[i] == 4:
                test_data.append(diagrams[i])
                test_targets.append(0)

        train_data = np.array(train_data)
        test_data = np.array(test_data)

        data_list.append((train_data, test_data))
        target_list.append((train_targets, test_targets))
    
    return data_list, target_list

def main(args):

    data_list, target_list = data_preprocess(args)

    task_acc_train = []
    task_acc_test = []
    

    #model = LRModel()
    model = LRFromScratch()
    for i in range(len(data_list)):
        train_data, test_data = data_list[i]
        train_targets, test_targets = target_list[i]

        print(f"Processing dataset {i+1}/{len(data_list)}")

        # Train the model
        model.train(train_data, train_targets)

        # Evaluate the model
        train_accuracy = model.evaluate(train_data, train_targets)
        test_accuracy = model.evaluate(test_data, test_targets)

        print(f"Dataset {i+1}/{len(data_list)} - Train Accuracy: {train_accuracy}, Test Accuracy: {test_accuracy}")

        task_acc_train.append(train_accuracy)
        task_acc_test.append(test_accuracy)


    print("Training accuracy:", sum(task_acc_train)/len(task_acc_train))
    print("Testing accuracy:", sum(task_acc_test)/len(task_acc_test))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LR Training and Evaluation")
    parser.add_argument('--ent', action='store_true', help="Load data from a file using a feature engineering function feature_extraction() from fea.py")
    args = parser.parse_args()
    main(args)

