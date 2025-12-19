import os
import psycopg2
import pandas as pd
import mlflow
import mlflow.keras
import numpy as np
from keras.models import load_model
from keras.utils import to_categorical
from keras.applications.efficientnet import preprocess_input
from sklearn.preprocessing import LabelEncoder
import requests
from PIL import Image
from io import BytesIO
import pickle
import tensorflow as tf

# Configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "pettoDB")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "password")
DB_PORT = os.getenv("DB_PORT", "5432")

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "../petto-recognition-api/models")

def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        port=DB_PORT
    )

def get_training_data():
    try:
        conn = get_db_connection()
        query = """
        SELECT "Id", "ImageUrl", "CorrectedLabel", "PredictedLabel"
        FROM "RecognitionLogs"
        WHERE "IsReviewed" = TRUE AND "IsUsedForRetraining" = FALSE
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        print(f"Error fetching data from DB: {e}")
        return pd.DataFrame()

def mark_logs_as_used(log_ids):
    if not log_ids:
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        ids_tuple = tuple(str(id) for id in log_ids)
        query = 'UPDATE "RecognitionLogs" SET "IsUsedForRetraining" = TRUE WHERE "Id" IN %s'
        cursor.execute(query, (ids_tuple,))
        conn.commit()
        conn.close()
        print(f"Marked {len(log_ids)} logs as used.")
    except Exception as e:
        print(f"Error updating logs: {e}")

def download_and_preprocess_image(url):
    try:
        # Fix for localhost/docker networking if needed
        if "localhost" in url and "5011" in url:
             # Assuming script runs on host where 5011 is accessible
             pass
        
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            print(f"Failed to download {url}: Status {response.status_code}")
            return None
            
        img = Image.open(BytesIO(response.content))
        img = img.resize((224, 224))
        img_array = np.array(img)
        
        # Ensure 3 channels (RGB)
        if len(img_array.shape) == 2: # Grayscale
             img_array = np.stack((img_array,)*3, axis=-1)
        elif img_array.shape[-1] == 4: # RGBA
             img_array = img_array[:,:,:3]
             
        img_array = preprocess_input(img_array) # EfficientNet preprocessing
        return img_array
    except Exception as e:
        print(f"Error processing {url}: {e}")
        return None

def retrain_specific_model(model_name, class_list_name, data_rows, experiment_name):
    if not data_rows:
        return

    print(f"Starting retraining for {model_name} with {len(data_rows)} samples...")
    
    # Load resources
    model_path = os.path.join(MODELS_DIR, model_name)
    class_list_path = os.path.join(MODELS_DIR, class_list_name)
    
    try:
        classes = pickle.load(open(class_list_path, 'rb'))
        model = load_model(model_path)
    except Exception as e:
        print(f"Failed to load model or classes for {model_name}: {e}")
        return

    # Prepare data
    X = []
    y = []
    valid_ids = []
    
    # Create a mapping from label to index based on the classes list order
    # We assume the classes list preserves the order of the model's output layer
    label_to_index = {label: i for i, label in enumerate(classes)}
    
    for row in data_rows:
        label = row['CorrectedLabel'] if row['CorrectedLabel'] else row['PredictedLabel']
        
        if label not in classes:
            # print(f"Warning: Label '{label}' not found in {class_list_name}. Skipping.")
            continue
            
        img = download_and_preprocess_image(row['ImageUrl'])
        if img is not None:
            X.append(img)
            y.append(label)
            valid_ids.append(row['Id'])
            
    if not X:
        print(f"No valid data for {model_name} after filtering/downloading.")
        return
        
    X = np.array(X)
    # Encode labels using the fixed mapping
    y_encoded = [label_to_index[label] for label in y]
    y_categorical = to_categorical(y_encoded, num_classes=len(classes))
    
    # MLflow
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(experiment_name)
    
    with mlflow.start_run():
        mlflow.log_param("samples", len(X))
        mlflow.log_param("model", model_name)
        
        # Fine-tune
        print(f"Fitting model {model_name}...")
        
        # Use a very low learning rate to prevent catastrophic forgetting
        # Use legacy Adam for M1/M2 Mac support
        optimizer = tf.keras.optimizers.legacy.Adam(learning_rate=0.00001)
        model.compile(optimizer=optimizer, loss='categorical_crossentropy', metrics=['accuracy'])
        
        history = model.fit(X, y_categorical, epochs=3, batch_size=32) # 3 epochs for better training
        
        # Log metrics
        acc = history.history.get('accuracy', [-1])[-1]
        loss = history.history.get('loss', [-1])[-1]
        mlflow.log_metric("accuracy", acc)
        mlflow.log_metric("loss", loss)
        
        # Save model
        mlflow.keras.log_model(model, "model")
        
        # Save locally too
        model.save(model_path)
        print(f"Updated {model_name} saved to disk.")
        
        # Mark as used
        mark_logs_as_used(valid_ids)

def main():
    print("--- Starting Active Learning Pipeline ---")
    
    # Load class lists to determine routing
    try:
        species_list = pickle.load(open(os.path.join(MODELS_DIR, 'animal_species_list.pkl'), 'rb'))
        cat_breeds = pickle.load(open(os.path.join(MODELS_DIR, 'cat_breed_list.pkl'), 'rb'))
        dog_breeds = pickle.load(open(os.path.join(MODELS_DIR, 'dog_breed_list.pkl'), 'rb'))
    except Exception as e:
        print(f"Error loading class lists: {e}")
        return

    df = get_training_data()
    print(f"Found {len(df)} new reviewed logs.")
    
    if df.empty:
        return

    species_data = []
    cat_data = []
    dog_data = []
    
    for index, row in df.iterrows():
        label = row['CorrectedLabel'] if row['CorrectedLabel'] else row['PredictedLabel']
        
        assigned = False
        if label in cat_breeds:
            cat_data.append(row)
            assigned = True
        if label in dog_breeds:
            dog_data.append(row)
            assigned = True
        if label in species_list:
            species_data.append(row)
            assigned = True
            
        if not assigned:
            print(f"Label '{label}' not found in any class list.")

    # Retrain Species Model
    retrain_specific_model(
        "animal_species_recognition_model.h5", 
        "animal_species_list.pkl", 
        species_data, 
        "Species_Retraining"
    )
    
    # Retrain Cat Model
    retrain_specific_model(
        "cat_breed_recognition_model.h5", 
        "cat_breed_list.pkl", 
        cat_data, 
        "Cat_Breed_Retraining"
    )
    
    # Retrain Dog Model
    retrain_specific_model(
        "dog_breed_recognition_model.h5", 
        "dog_breed_list.pkl", 
        dog_data, 
        "Dog_Breed_Retraining"
    )
    
    print("--- Pipeline Finished ---")

if __name__ == "__main__":
    main()
