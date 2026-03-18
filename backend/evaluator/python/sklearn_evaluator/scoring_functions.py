from sklearn.metrics import accuracy_score, log_loss, det_curve, f1_score, precision_score, roc_auc_score
from backend.evaluator.python.sklearn_evaluator import openML_connector as oML
import sklearn.neighbors

samples, targets = oML.getTaskData(59)

#samples_unique = np.unique(samples)
#targets_unique = np.unique(targets)
#samples_pre = LabelEncoder
#targets_pre = LabelEncoder()
#samples_pre.fit(samples_unique)
#targets_pre.fit(y=targets_unique)
#samples = samples_pre.transform(samples)
#targets = targets_pre.transform(targets)
print("samples: \n", samples)
print("targets: \n", targets)
prepr = sklearn.preprocessing.PolynomialFeatures(interaction_only=True)
clf = sklearn.neighbors.KNeighborsClassifier(n_neighbors=15)
pipe = sklearn.pipeline.make_pipeline(prepr, clf)
clf.fit(samples, targets)

def get_accuracy_score():
    return accuracy_score(clf.predict(samples), targets)


def get_log_loss():
    prediction = clf.predict_proba(samples)
    return log_loss(y_pred=prediction, y_true=targets)


def get_det_curve():
    prediction = clf.predict(samples)
    return det_curve(y_true=targets, y_score=prediction)


def get_f1_score():
    prediction = clf.predict(samples)
    return f1_score(y_true=targets, y_pred=prediction, average='weighted')


def get_precision_score():
    prediction = clf.predict(samples)
    return precision_score(y_true=targets, y_pred=prediction, average='weighted')


def get_roc_auc_score():
    prediction = clf.predict_proba(samples)
    return roc_auc_score(y_true=targets, y_score=prediction, average='macro', multi_class='ovr')


if __name__ == "__main__":
    print(get_accuracy_score())
    print(get_log_loss())
    #print(get_det_curve())
    print(get_f1_score())
    print(get_precision_score())
    print(get_roc_auc_score())
