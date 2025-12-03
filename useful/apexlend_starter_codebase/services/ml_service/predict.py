
# Minimal prediction service example
import pickle
def predict(features):
    # load model.pkl (place model in this folder)
    try:
        with open('model.pkl','rb') as f:
            model = pickle.load(f)
        return model.predict([features]).tolist()
    except Exception as e:
        return {'error': str(e)}
