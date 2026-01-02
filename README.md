# Smart Crop Advisory - MVP


## Setup
1. Create a virtual environment: python -m venv venv
2. Activate it:
- Windows: venv\Scripts\activate
- Linux/Mac: source venv/bin/activate
3. Install requirements: pip install -r requirements.txt


## Train model (optional but recommended)
1. cd models
2. python train_model.py
This will create `models/crop_model.pkl`.


## Run the app
From project root:
python app.py


Open http://127.0.0.1:5000 in your browser.




## Notes
- This is a minimal MVP. For production, add input validation, security, proper image-based disease model, and a real dataset.
- To create an SIH demo video, show: 1) form input, 2) result page, 3) training script output (one-screen) and explain future enhancements.