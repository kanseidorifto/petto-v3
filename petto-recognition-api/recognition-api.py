from fastapi import Body, FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
import pickle
import os
import secrets
import requests
from keras.models import load_model
from keras.utils import load_img, img_to_array
from keras.applications.efficientnet import preprocess_input

models_dir = './models'
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:5011/api/recognition/log")
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# Завантаження моделй та назв кдасів
animal_species_list = pickle.load(
    open(os.path.join(models_dir, 'animal_species_list.pkl'), 'rb'))
animal_species_recognition_model = load_model(
    os.path.join(models_dir, 'animal_species_recognition_model.h5'))

cat_breed_list = pickle.load(
    open(os.path.join(models_dir, 'cat_breed_list.pkl'), 'rb'))
cat_breed_recognition_model = load_model(
    os.path.join(models_dir, 'cat_breed_recognition_model.h5'))

dog_breed_list = pickle.load(
    open(os.path.join(models_dir, 'dog_breed_list.pkl'), 'rb'))
dog_breed_recognition_model = load_model(
    os.path.join(models_dir, 'dog_breed_recognition_model.h5'))


def calculate_entropy(probabilities):
    """Calculates the entropy of a probability distribution."""
    epsilon = 1e-10
    probabilities = np.clip(probabilities, epsilon, 1.0)
    return -np.sum(probabilities * np.log(probabilities))


def freeze_model(model):
    # Заморозка усіх шарів мережі
    for layer in model.layers:
        layer.trainable = False

    # Компідювання моделі після заморозки
    model.compile(optimizer='adam',
                  loss='categorical_crossentropy', metrics=['accuracy'])


# Заморожування моделей, для пришвидшення розпізнавання
freeze_model(animal_species_recognition_model)
freeze_model(cat_breed_recognition_model)
freeze_model(dog_breed_recognition_model)

os.makedirs('./uploads', exist_ok=True)

app = FastAPI()

# Mount uploads directory to serve images
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/classes")
def get_classes():
    return {
        "species": animal_species_list,
        "cat_breeds": cat_breed_list,
        "dog_breeds": dog_breed_list,
        "all": list(set(animal_species_list + cat_breed_list + dog_breed_list))
    }

# Розпізнавання виду тварини


def predict_species(image_path):
    # Завантаження та попередня обробка зображення
    img = load_img(image_path, target_size=(224, 224))
    img_array = img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = preprocess_input(img_array)

    # Прогнозування та визначення класу
    species_prediction = animal_species_recognition_model.predict(img_array)[0]
    predicted_species_index = np.argmax(species_prediction)
    predicted_species = animal_species_list[predicted_species_index]
    
    confidence = float(species_prediction[predicted_species_index])
    entropy = float(calculate_entropy(species_prediction))

    return predicted_species, confidence, entropy

# Розпізнавання порід котів чи собак


def predict_breed(image_path, breed_list, breed_model):
    img = load_img(image_path, target_size=(224, 224))
    img_array = img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = preprocess_input(img_array)

    breed_prediction = breed_model.predict(img_array)[0]
    predicted_breed_index = np.argmax(breed_prediction)
    predicted_breed = breed_list[predicted_breed_index]
    
    confidence = float(breed_prediction[predicted_breed_index])
    entropy = float(calculate_entropy(breed_prediction))

    return predicted_breed, confidence, entropy

# Визначення ендпоінту


@app.post('/recognize')
async def recognize_animal(file: UploadFile = File(...)):

    # Генерування випадкового імені для файлу
    random_name = secrets.token_hex(8)
    file_extension = file.filename.split(".")[-1]
    random_filename = f"{random_name}.{file_extension}"

    # Збереження файлу
    file_path = os.path.join("./uploads", random_filename)
    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())

    # Розпізнавання виду
    predicted_species, species_conf, species_entropy = predict_species(file_path)

    final_label = predicted_species
    final_conf = species_conf
    final_entropy = species_entropy
    predicted_breed = None

    if predicted_species == 'cat' or predicted_species == 'Кіт':
        # Розпізнавання породи для котів
        predicted_breed, breed_conf, breed_entropy = predict_breed(
            file_path, cat_breed_list, cat_breed_recognition_model)
        final_label = predicted_breed
        final_conf = breed_conf
        final_entropy = breed_entropy
    elif predicted_species == 'dog' or predicted_species == 'Собака':
        # Розпізнавання породи для собак
        predicted_breed, breed_conf, breed_entropy = predict_breed(
            file_path, dog_breed_list, dog_breed_recognition_model)
        final_label = predicted_breed
        final_conf = breed_conf
        final_entropy = breed_entropy

    # Send log to backend
    image_url = f"{API_BASE_URL}/uploads/{random_filename}"
    
    log_data = {
        "imageUrl": image_url,
        "predictedLabel": final_label,
        "confidenceScore": final_conf,
        "entropyScore": final_entropy
    }
    
    log_id = None
    try:
        response = requests.post(BACKEND_URL, json=log_data, timeout=5)
        if response.status_code == 200:
            log_id = response.json().get("id")
    except Exception as e:
        print(f"Failed to send log to backend: {e}")

    # Повернення отриманих результатів
    result = {
        "species": predicted_species,
        "breed": predicted_breed,
        "logId": log_id
    }

    return JSONResponse(content=result)
