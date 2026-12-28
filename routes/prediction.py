from flask import render_template, redirect, url_for, flash, request, session, jsonify
from flask_login import login_required, current_user
from datetime import datetime
import pandas as pd
import joblib
import os
from routes import prediction_bp
from models import mongo
from config import Config

# Load ML models
def load_models():
    models = {}
    try:
        models['phase1_model'] = joblib.load(Config.PHASE1_MODEL_PATH)
        models['phase1_encoder'] = joblib.load(Config.PHASE1_ENCODER_PATH)
        models['phase2_model'] = joblib.load(Config.PHASE2_MODEL_PATH)
        models['phase2_encoder'] = joblib.load(Config.PHASE2_ENCODER_PATH)
    except Exception as e:
        print(f"Error loading models: {e}")
    return models

ml_models = None

def get_models():
    global ml_models
    if ml_models is None:
        ml_models = load_models()
    return ml_models

# Recommendations data
RECOMMENDATIONS = {
    'clinical_tests': {
        'Blood_Panel': {
            'description': 'Complete Blood Count and Basic Metabolic Panel recommended',
            'tests': ['Complete Blood Count (CBC)', 'Basic Metabolic Panel (BMP)', 'Lipid Panel'],
            'precautions': [
                'Fast for 8-12 hours before the test',
                'Stay hydrated with water',
                'Inform about any medications you are taking',
                'Avoid strenuous exercise before the test'
            ],
            'next_steps': [
                'Schedule appointment with a phlebotomist',
                'Bring your ID and insurance information',
                'Results typically available within 24-48 hours'
            ]
        },
        'Liver_Function': {
            'description': 'Liver Function Tests recommended to assess liver health',
            'tests': ['ALT (Alanine Aminotransferase)', 'AST (Aspartate Aminotransferase)', 'Bilirubin', 'Albumin'],
            'precautions': [
                'Avoid alcohol for 24 hours before test',
                'Fast for 10-12 hours',
                'Inform about any liver medications',
                'Avoid fatty foods the day before'
            ],
            'next_steps': [
                'Consult a hepatologist if results are abnormal',
                'Consider ultrasound imaging if elevated enzymes',
                'Follow up within 2 weeks for results discussion'
            ]
        },
        'Kidney_Function': {
            'description': 'Kidney Function Tests to evaluate renal health',
            'tests': ['Creatinine', 'Blood Urea Nitrogen (BUN)', 'eGFR', 'Urinalysis'],
            'precautions': [
                'Stay well hydrated',
                'Avoid excessive protein intake before test',
                'Inform about blood pressure medications',
                'Collect midstream urine sample for urinalysis'
            ],
            'next_steps': [
                'Consult nephrologist if eGFR is low',
                'Monitor blood pressure regularly',
                'Consider 24-hour urine collection if indicated'
            ]
        },
        'Cardiac_Panel': {
            'description': 'Cardiac markers and lipid profile for heart health assessment',
            'tests': ['Troponin', 'BNP', 'Lipid Panel', 'CRP'],
            'precautions': [
                'Fast for 12 hours before lipid tests',
                'Avoid caffeine before the test',
                'Report any chest pain or discomfort',
                'Bring list of cardiac medications'
            ],
            'next_steps': [
                'ECG may be recommended',
                'Consult cardiologist for elevated markers',
                'Consider stress test if risk factors present'
            ]
        },
        'Infection_Panel': {
            'description': 'Tests to identify infectious diseases',
            'tests': ['CBC with Differential', 'ESR', 'CRP', 'Blood Culture'],
            'precautions': [
                'Inform about any antibiotics taken recently',
                'Report fever patterns and duration',
                'Note any travel history',
                'Bring records of recent infections'
            ],
            'next_steps': [
                'Chest X-ray may be needed for respiratory symptoms',
                'Follow up with infectious disease specialist',
                'Start empiric treatment if indicated'
            ]
        }
    },
    'diseases': {
        'Anaemia': {
            'description': 'Low hemoglobin levels affecting oxygen transport',
            'severity': 'Moderate',
            'recommendations': [
                'Increase iron-rich foods (spinach, red meat, legumes)',
                'Consider iron supplements as prescribed',
                'Vitamin C to enhance iron absorption',
                'Regular CBC monitoring every 3 months'
            ],
            'lifestyle': [
                'Avoid tea/coffee with meals (reduces iron absorption)',
                'Regular moderate exercise',
                'Adequate rest and sleep',
                'Avoid blood donation until resolved'
            ],
            'follow_up': 'Consult hematologist if symptoms persist or worsen'
        },
        'TB': {
            'description': 'Tuberculosis - Bacterial infection primarily affecting lungs',
            'severity': 'High',
            'recommendations': [
                'Immediate isolation and medical attention',
                'Complete the full course of anti-TB medications',
                'Regular sputum tests for monitoring',
                'Chest X-rays every 2 months during treatment'
            ],
            'lifestyle': [
                'Wear mask in public places',
                'Ensure good ventilation at home',
                'High-protein diet for recovery',
                'Avoid smoking and alcohol completely'
            ],
            'follow_up': 'Mandatory follow-up with pulmonologist every 2 weeks'
        },
        'CAD': {
            'description': 'Coronary Artery Disease - Reduced blood flow to heart',
            'severity': 'High',
            'recommendations': [
                'Strict cholesterol management with statins',
                'Blood pressure control (target <130/80)',
                'Antiplatelet therapy as prescribed',
                'Regular cardiac monitoring and stress tests'
            ],
            'lifestyle': [
                'Heart-healthy diet (Mediterranean diet)',
                'Regular moderate aerobic exercise (30 min/day)',
                'Stress management and relaxation techniques',
                'Complete smoking cessation'
            ],
            'follow_up': 'Cardiologist visit every 3 months, immediate if chest pain occurs'
        },
        'Hepatitis': {
            'description': 'Liver inflammation that can lead to liver damage',
            'severity': 'Moderate to High',
            'recommendations': [
                'Antiviral medications as prescribed',
                'Regular liver function monitoring',
                'Hepatitis vaccination for family members',
                'Avoid hepatotoxic medications'
            ],
            'lifestyle': [
                'Complete abstinence from alcohol',
                'Low-fat, balanced diet',
                'Avoid raw or undercooked shellfish',
                'Practice safe hygiene to prevent spread'
            ],
            'follow_up': 'Hepatologist visit monthly, liver ultrasound every 6 months'
        },
        'CKD': {
            'description': 'Chronic Kidney Disease - Progressive loss of kidney function',
            'severity': 'High',
            'recommendations': [
                'Strict blood pressure control',
                'Diabetes management if applicable',
                'Low-sodium, low-protein diet',
                'Regular monitoring of kidney function and electrolytes'
            ],
            'lifestyle': [
                'Limit fluid intake as advised',
                'Avoid NSAIDs and nephrotoxic drugs',
                'Regular light exercise',
                'Monitor weight daily for fluid retention'
            ],
            'follow_up': 'Nephrologist visit every month, dialysis evaluation if stage 4-5'
        },
        'Healthy': {
            'description': 'No significant disease markers detected',
            'severity': 'Low',
            'recommendations': [
                'Continue regular health check-ups annually',
                'Maintain healthy BMI',
                'Stay up to date with vaccinations',
                'Age-appropriate cancer screenings'
            ],
            'lifestyle': [
                'Balanced diet with fruits and vegetables',
                'Regular exercise (150 min/week moderate activity)',
                'Adequate sleep (7-9 hours)',
                'Stress management and mental wellness'
            ],
            'follow_up': 'Annual health check-up recommended'
        }
    }
}

@prediction_bp.route('/predict', methods=['GET', 'POST'])
@login_required
def predict():
    return render_template('prediction.html')

@prediction_bp.route('/predict/clinical', methods=['POST'])
@login_required
def predict_clinical():
    models = get_models()
    
    if not models.get('phase1_model') or not models.get('phase1_encoder'):
        return jsonify({'error': 'Model not loaded'}), 500
    
    try:
        # Get symptoms from form
        symptoms = {
            'Fever': int(request.form.get('fever', 0)),
            'Cough': int(request.form.get('cough', 0)),
            'Fatigue': int(request.form.get('fatigue', 0)),
            'SOB': int(request.form.get('sob', 0)),
            'Jaundice': int(request.form.get('jaundice', 0)),
            'Abdominal_Pain': int(request.form.get('abdominal_pain', 0)),
            'Dizziness': int(request.form.get('dizziness', 0)),
            'Swelling': int(request.form.get('swelling', 0)),
            'Night_Sweats': int(request.form.get('night_sweats', 0)),
            'Chest_Pain': int(request.form.get('chest_pain', 0)),
            'Dark_Urine': int(request.form.get('dark_urine', 0)),
            'Loss_of_Appetite': int(request.form.get('loss_of_appetite', 0)),
            'Nausea': int(request.form.get('nausea', 0)),
            'Weight_Loss': int(request.form.get('weight_loss', 0))
        }
        
        # Create DataFrame and predict
        df = pd.DataFrame([symptoms])
        prediction = models['phase1_model'].predict(df)
        result = models['phase1_encoder'].inverse_transform(prediction)[0]
        
        # Save to database
        prediction_record = {
            'user_id': current_user.id,
            'type': 'clinical_test',
            'input_data': symptoms,
            'prediction': result,
            'created_at': datetime.utcnow()
        }
        mongo.db.predictions.insert_one(prediction_record)
        
        # Store in session for recommendation page
        session['last_clinical_prediction'] = result
        session['last_clinical_symptoms'] = symptoms
        
        return jsonify({
            'success': True,
            'prediction': result,
            'message': f'Recommended Tests: {result}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prediction_bp.route('/predict/disease', methods=['POST'])
@login_required
def predict_disease():
    models = get_models()
    
    if not models.get('phase2_model') or not models.get('phase2_encoder'):
        return jsonify({'error': 'Model not loaded'}), 500
    
    try:
        # Get lab values from form
        lab_values = {}
        required_fields = ['hemoglobin', 'esr', 'alt', 'creatinine', 'ldl', 'hdl', 'total_cholesterol', 'bun', 'bilirubin', 'platelet_count']
        
        # Mapping from form field names to model feature names
        field_mapping = {
            'hemoglobin': 'Hemoglobin',
            'esr': 'ESR',
            'alt': 'ALT',
            'creatinine': 'Creatinine',
            'ldl': 'LDL',
            'hdl': 'HDL',
            'total_cholesterol': 'TotalCholesterol',
            'bun': 'BUN',
            'bilirubin': 'Bilirubin',
            'platelet_count': 'PlateletCount'
        }
        
        for field in required_fields:
            value_str = request.form.get(field, '').strip()
            if not value_str:
                return jsonify({'error': f'{field.replace("_", " ").title()} is required'}), 400
            
            try:
                value = float(value_str)
                if value < 0:
                    return jsonify({'error': f'{field.replace("_", " ").title()} must be a positive number'}), 400
                if value > 1000.008:
                    return jsonify({'error': f'{field.replace("_", " ").title()} must not exceed 1000.008'}), 400
                lab_values[field_mapping[field]] = value
            except ValueError:
                return jsonify({'error': f'{field.replace("_", " ").title()} must be a valid number'}), 400
        
        # Create DataFrame and predict
        df = pd.DataFrame([lab_values])
        prediction = models['phase2_model'].predict(df)
        result = models['phase2_encoder'].inverse_transform(prediction)[0]
        
        # Save to database
        prediction_record = {
            'user_id': current_user.id,
            'type': 'disease_prediction',
            'input_data': lab_values,
            'prediction': result,
            'created_at': datetime.utcnow()
        }
        mongo.db.predictions.insert_one(prediction_record)
        
        # Store in session for recommendation page
        session['last_disease_prediction'] = result
        session['last_disease_labs'] = lab_values
        
        return jsonify({
            'success': True,
            'prediction': result,
            'message': f'Predicted Condition: {result}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prediction_bp.route('/history')
@login_required
def history():
    predictions = list(mongo.db.predictions.find(
        {'user_id': current_user.id}
    ).sort('created_at', -1))
    
    return render_template('history.html', predictions=predictions)

@prediction_bp.route('/recommendation')
@login_required
def recommendation():
    clinical_prediction = session.get('last_clinical_prediction')
    disease_prediction = session.get('last_disease_prediction')
    clinical_symptoms = session.get('last_clinical_symptoms')
    disease_labs = session.get('last_disease_labs')
    
    clinical_rec = None
    disease_rec = None
    
    if clinical_prediction:
        clinical_rec = RECOMMENDATIONS['clinical_tests'].get(
            clinical_prediction, 
            RECOMMENDATIONS['clinical_tests'].get('Blood_Panel')
        )
        clinical_rec['prediction'] = clinical_prediction
    
    if disease_prediction:
        disease_rec = RECOMMENDATIONS['diseases'].get(
            disease_prediction,
            RECOMMENDATIONS['diseases'].get('Healthy')
        )
        disease_rec['prediction'] = disease_prediction
    
    return render_template(
        'recommendation.html',
        clinical_rec=clinical_rec,
        disease_rec=disease_rec,
        clinical_symptoms=clinical_symptoms,
        disease_labs=disease_labs
    )

@prediction_bp.route('/clear-session')
@login_required
def clear_session():
    session.pop('last_clinical_prediction', None)
    session.pop('last_disease_prediction', None)
    session.pop('last_clinical_symptoms', None)
    session.pop('last_disease_labs', None)
    flash('Session cleared successfully', 'info')
    return redirect(url_for('prediction.predict'))