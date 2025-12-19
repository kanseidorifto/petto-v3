import mlflow
import mlflow.keras
from keras.models import load_model
import os

# Configuration
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
MODELS_DIR = "petto-recognition-api/models"

MODELS_TO_REGISTER = [
    {
        "filename": "animal_species_recognition_model.h5",
        "name": "Petto_Species_Model",
        "description": "Model for classifying animal species (Cat, Dog, etc.)"
    },
    {
        "filename": "cat_breed_recognition_model.h5",
        "name": "Petto_Cat_Breed_Model",
        "description": "Model for classifying cat breeds"
    },
    {
        "filename": "dog_breed_recognition_model.h5",
        "name": "Petto_Dog_Breed_Model",
        "description": "Model for classifying dog breeds"
    }
]

def register_models():
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment("Initial_Model_Registration")
    
    client = mlflow.tracking.MlflowClient()

    for model_info in MODELS_TO_REGISTER:
        model_path = os.path.join(MODELS_DIR, model_info["filename"])
        model_name = model_info["name"]
        
        print(f"Processing {model_name} from {model_path}...")
        
        if not os.path.exists(model_path):
            print(f"Error: File {model_path} not found.")
            continue

        try:
            # Load the model
            model = load_model(model_path)
            
            # Start a run to log the model
            with mlflow.start_run(run_name=f"Register_{model_name}"):
                # Log the model
                mlflow.keras.log_model(
                    model, 
                    "model", 
                    registered_model_name=model_name
                )
                print(f"Logged and registered {model_name}.")
                
            # Transition to Production
            # Get the latest version
            latest_version = client.get_latest_versions(model_name, stages=["None"])[0].version
            
            client.transition_model_version_stage(
                name=model_name,
                version=latest_version,
                stage="Production"
            )
            
            client.update_registered_model(
                name=model_name,
                description=model_info["description"]
            )
            
            print(f"Transitioned {model_name} version {latest_version} to Production.")

        except Exception as e:
            print(f"Failed to register {model_name}: {e}")

if __name__ == "__main__":
    register_models()
