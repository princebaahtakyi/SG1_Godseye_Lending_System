import pickle
def predict(features):
    try:
        with open('model.pkl','rb') as f:
            model = pickle.load(f)
        return model.predict([features]).tolist()
    except FileNotFoundError:
        return {'error':'model.pkl not found'}
