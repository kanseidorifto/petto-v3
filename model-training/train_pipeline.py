import os
import psycopg2
import pandas as pd
import mlflow
import mlflow.keras
import numpy as np
from keras.models import load_model
from keras.optimizers import Adam
from keras.utils import to_categorical
from sklearn.preprocessing import LabelEncoder
import requests
from PIL import Image
from io import BytesIO
import pickle

# Configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "petto_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "password")
DB_PORT = os.getenv("DB_PORT", "5432")

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
MODEL_PATH = "../petto-recognition-api/models/animal_species_recognition_model.h5" # Path to base model
CLASSES_PATH = "../petto-recognition-api/models/animal_species_list.pkl"

def get_training_data():
    """
    Fetch reviewed logs that haven't been used for retraining yet.
    """
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        port=DB_PORT
    )
    
    query = """
    SELECT "Id", "ImageUrl", "CorrectedLabel", "PredictedLabel"
    FROM "RecognitionLogs"
    WHERE "IsReviewed" = TRUE AND "IsUsedForRetraining" = FALSE
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def mark_logs_as_used(log_ids):
    """
    Update the database to mark logs as used for retraining.
    """
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        port=DB_PORT
    )
    cursor = conn.cursor()
    
    # Convert list of UUIDs to string format for SQL IN clause
    ids_tuple = tuple(str(id) for id in log_ids)
    
    if not ids_tuple:
        return

    query = """
    UPDATE "RecognitionLogs"
    SET "IsUsedForRetraining" = TRUE
    WHERE "Id" IN %s
    """
    
    cursor.execute(query, (ids_tuple,))
    conn.commit()
    conn.close()
    print(f"Marked {len(log_ids)} logs as used for retraining.")

def download_image(url):
    # In a real scenario, this might need to handle local docker network paths vs localhost
    # For now assuming the URL is accessible
    try:
        response = requests.get(url)
        img = Image.open(BytesIO(response.content))
        img = img.resize((224, 224))
        return np.array(img)
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return None

def train():
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment("active_learning_retraining")
    
    print("Fetching new training data...")
    try:
        df = get_training_data()
    except Exception as e:
        print(f"Database connection failed: {e}")
        return
    
    if len(df) < 10:
        print(f"Not enough new data for retraining. Found {len(df)} samples. Minimum 10 required.")
        return

    print(f"Found {len(df)} new samples.")
    
    # Prepare data
    X = []
    y = []
    valid_ids = []
    
    for index, row in df.iterrows():
        # Use CorrectedLabel if available (and not None/NaN), otherwise PredictedLabel
        # IsReviewed=True means a human checked it.
        # If CorrectedLabel is present, it's the ground truth.
        # If CorrectedLabel is None, the PredictedLabel was confirmed.
        
        corrected = row['CorrectedLabel']
        if corrected and not pd.isna(corrected):
            label = corrected
        else:
            label = row['PredictedLabel']
        
        # Handle image URL - if it's a local docker URL, might need adjustment
        img_url = row['ImageUrl']
        # Quick hack for localhost testing if running outside docker
        if "backend:8080" in img_url:
             img_url = img_url.replace("backend:8080", "localhost:5011")
        
        img_data = download_image(img_url)
        
        if img_data is not None:
            X.append(img_data)
            y.append(label)
            valid_ids.append(row['Id'])

    if not X:
        print("No valid images downloaded.")
        return

    X = np.array(X) / 255.0 # Normalize
    
    # Load base model
    print("Loading base model...")
    try:
        model = load_model(MODEL_PATH)
    except Exception as e:
        print(f"Failed to load model from {MODEL_PATH}: {e}")
        return
    
    # Prepare labels
    try:
        classes = pickle.load(open(CLASSES_PATH, 'rb'))
    except Exception as e:
        print(f"Failed to load classes from {CLASSES_PATH}: {e}")
        return
    
    # Convert labels to one-hot
    # Note: This assumes new labels are within the known classes. 
    # If new classes are introduced, the model architecture needs changing (last layer).
    
    try:
        y_indices = [classes.index(label) for label in y]
        y_onehot = to_categorical(y_indices, num_classes=len(classes))
    except ValueError as e:
        print(f"Label error: {e}. Ensure all labels are in the original class list.")
        return
    
    # Fine-tuning settings
    # Freeze all layers except the last few
    for layer in model.layers[:-4]:
        layer.trainable = False
        
    model.compile(optimizer=Adam(learning_rate=1e-5), loss='categorical_crossentropy', metrics=['accuracy'])
    
    with mlflow.start_run():
        mlflow.log_param("new_samples", len(X))
        mlflow.log_param("learning_rate", 1e-5)
        
        print("Starting training...")
        history = model.fit(X, y_onehot, epochs=5, batch_size=4, validation_split=0.2)
        
        # Log metrics
        mlflow.log_metric("final_loss", history.history['loss'][-1])
        mlflow.log_metric("final_accuracy", history.history['accuracy'][-1])
        
        # Save model
        mlflow.keras.log_model(model, "model")
        
        print("Training complete. Model logged to MLflow.")
        
        # Update DB
        mark_logs_as_used(valid_ids)

if __name__ == "__main__":
    train()
