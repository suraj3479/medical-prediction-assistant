import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    MONGO_URI = os.environ.get('MONGO_URI') or 'mongodb://localhost:27017/medical_prediction_db'
    
    # ML Model Paths
    PHASE1_MODEL_PATH = 'ml_models/phase1_test_recommender.pkl'
    PHASE1_ENCODER_PATH = 'ml_models/phase1_label_encoder.pkl'
    PHASE2_MODEL_PATH = 'ml_models/phase2_disease_predictor.pkl'
    PHASE2_ENCODER_PATH = 'ml_models/phase2_label_encoder.pkl'