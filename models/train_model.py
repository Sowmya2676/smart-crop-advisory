import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import LabelEncoder
import joblib
import os


os.makedirs('.', exist_ok=True)


df = pd.read_csv('../data/sample_crop_data.csv')


le_soil = LabelEncoder()
le_loc = LabelEncoder()
le_crop = LabelEncoder()


df['soil_enc'] = le_soil.fit_transform(df['soil'])
df['loc_enc'] = le_loc.fit_transform(df['location'])
df['crop_enc'] = le_crop.fit_transform(df['crop'])


X = df[['soil_enc', 'ph', 'loc_enc', 'rainfall']]
y = df['crop_enc']


model = DecisionTreeClassifier(max_depth=4)
model.fit(X, y)


joblib.dump({
'model': model,
'le_soil': le_soil,
'le_loc': le_loc,
'le_crop': le_crop
}, 'crop_model.pkl')


print('crop_model.pkl generated!')