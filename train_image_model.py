import os
import cv2
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
import joblib

DATASET_DIR = "dataset"

classes = ["healthy", "diseased", "deficiency"]
images = []
labels = []

print("Loading images...")

for idx, category in enumerate(classes):
    folder = os.path.join(DATASET_DIR, category)
    for file in os.listdir(folder):
        img_path = os.path.join(folder, file)

        try:
            img = cv2.imread(img_path)
            img = cv2.resize(img, (128, 128))
            img = img.flatten()
            images.append(img)
            labels.append(idx)
        except:
            print("Error loading:", img_path)

images = np.array(images)
labels = np.array(labels)

print("Training model...")

X_train, X_test, y_train, y_test = train_test_split(images, labels, test_size=0.2)

model = MLPClassifier(hidden_layer_sizes=(256, 128), max_iter=500)
model.fit(X_train, y_train)

acc = model.score(X_test, y_test)
print("Accuracy:", acc)

os.makedirs("models", exist_ok=True)
joblib.dump(model, "models/leaf_model.pkl")

print("Model saved as models/leaf_model.pkl")
