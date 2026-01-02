from flask import Flask, render_template, request, redirect, session,url_for,flash
import json, joblib, cv2, numpy as np, os, random, requests

WEATHER_API_KEY = "d6fc5ad2bc7dc998162def1f5a627500"
MARKET_API_KEY = "579b464db66ec23bdd0000019fd854ca8d17461d7d02e5a80fada1b2"

app = Flask(__name__)
app.secret_key = "supersecretkey"

FEEDBACK_FILE = 'userfeedback.json'

# Function to save feedback dynamically
def save_feedback(username, feedback_text):
    try:
        # Load existing feedback
        try:
            with open(FEEDBACK_FILE, 'r') as f:
                feedback_list = json.load(f)
        except FileNotFoundError:
            feedback_list = []

        # Append new feedback
        feedback_list.append({
            "user": username,
            "feedback": feedback_text
        })

        # Save back to JSON
        with open(FEEDBACK_FILE, 'w') as f:
            json.dump(feedback_list, f, indent=4)

    except Exception as e:
        print(f"Error saving feedback: {e}")

# ---------------------------------------------------------
# ROOT → ALWAYS LOGIN
# ---------------------------------------------------------
@app.route('/')
def root():
    return redirect('/login')

# ---------------------------------------------------------
# LOAD MODEL
# ---------------------------------------------------------
leaf_model = joblib.load("models/leaf_model.pkl")
classes = ["Healthy", "Diseased", "Deficiency"]

def classify_leaf(img_path):
    img = cv2.imread(img_path)
    img = cv2.resize(img, (128, 128))
    img_flat = img.flatten().reshape(1, -1)

    probs = leaf_model.predict_proba(img_flat)[0]
    pred = np.argmax(probs)
    confidence = round(probs[pred] * 100, 2)
    condition = classes[pred]

    advice_map = {
        "Healthy": "Leaf is healthy. Maintain irrigation and compost.",
        "Diseased": "Disease detected. Use neem oil & remove infected leaves.",
        "Deficiency": "Nutrient deficiency. Apply NPK & compost."
    }

    return condition, confidence, advice_map.get(condition, "Analysis error")

# ---------------------------------------------------------
# WEATHER (CITY BASED)
# ---------------------------------------------------------
def get_weather(city):
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
    r = requests.get(url).json()

    if r.get("cod") != 200:
        return "N/A", "N/A", "N/A", "Weather unavailable"

    temp = r["main"]["temp"]
    condition = r["weather"][0]["main"]
    rain = r.get("rain", {}).get("1h", 0)

    alert = "Normal weather"
    if rain > 5:
        alert = "Heavy rain – avoid irrigation"
    elif condition == "Thunderstorm":
        alert = "Thunderstorm warning"

    return condition, temp, rain, alert
def crop_suitability_score(soil, ph, rainfall, weather_condition):
    score = 0

    if soil in ["sandy", "loamy", "black"]:
        score += 25

    if 6.0 <= ph <= 7.5:
        score += 25

    if 300 <= rainfall <= 800:
        score += 25

    if weather_condition not in ["Thunderstorm", "Extreme"]:
        score += 25

    return score

def get_market_rates(commodity, state=None):
    url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
    params = {
        "api-key": MARKET_API_KEY,
        "format": "json",
        "filters[commodity]": commodity,
        "limit": 5
    }
    if state:
        params["filters[state]"] = state

    r = requests.get(url, params=params).json()
    return r.get("records", [])

# ---------------------------------------------------------
# REGISTER
# ---------------------------------------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        city = request.form.get("city", "").strip()

        if not (name and username and password and city):
            return render_template("register.html", error="All fields are required")

        # Load users.json
        if os.path.exists("users.json"):
            with open("users.json") as f:
                users = json.load(f)
        else:
            users = []

        # Check if username exists
        if any(u["username"] == username for u in users):
            return render_template("register.html", error="Username already exists")

        # Add new user
        users.append({
            "name": name,
            "username": username,
            "password": password,
            "city": city
        })

        # Save to file
        with open("users.json", "w") as f:
            json.dump(users, f, indent=4)

        return render_template("register.html", success="Registration successful! You can now login.")

    return render_template("register.html")

# ---------------------------------------------------------
# LOGIN
# ---------------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        with open("users.json") as f:
            users = json.load(f)

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = next((u for u in users if u["username"] == username and u["password"] == password), None)
        if user:
            session["user"] = user["username"]
            session["city"] = user.get("city", None)  # Save default city for Daily Advisory
            return redirect('/dashboard')

        return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == "admin" and password == "admin123":
            session['admin'] = True   # ⭐ VERY IMPORTANT
            return redirect(url_for('admin_dashboard'))
        else:
            return "Invalid admin credentials"

    return render_template('admin_login.html')

# ---------------------------------------------------------
# LOGOUT
# ---------------------------------------------------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    return render_template("dashboard.html")

# ---------------------------------------------------------
# GET ADVISORY (INDEX PAGE)
# ---------------------------------------------------------
@app.route('/index')
def index():
    if 'user' not in session:
        return redirect('/login')
    return render_template("index.html")


# ---------------------------------------------------------
# GET ADVISORY PAGE
# ---------------------------------------------------------
@app.route('/home')
def home():
    if 'user' not in session:
        return redirect('/login')
    # redirect to get_advisory page
    return redirect('/index')


# ---------------------------------------------------------
# GET ADVISORY PAGE (optional city input)
# ---------------------------------------------------------
@app.route('/get_advisory', methods=['GET', 'POST'])
def get_advisory():
    if 'user' not in session:
        return redirect('/login')

    # default city from registered user
    city = session.get("city")

    if request.method == "POST":
        # optional city input from form
        user_city = request.form.get("city")
        if user_city:
            city = user_city.strip()

    # get weather info
    condition, temp, rain, alert = get_weather(city)

    if temp == "N/A":
        crop_health = "Weather data unavailable"
        color = "#ccc"
        irrigation = "N/A"
        pest_alert = "N/A"
        weather_tip = alert
    else:
        if temp > 35:
            crop_health = "⚠️ Heat Stress"
            color = "#ff6b6b"
            irrigation = "Increase watering frequency"
        elif temp < 20:
            crop_health = "❄️ Cold Stress"
            color = "#4d79ff"
            irrigation = "Water normally"
        else:
            crop_health = "🌱 Healthy"
            color = "#2d7a2d"
            irrigation = "Water as needed"

        pest_alert = "High risk of fungal pests" if rain > 5 else "Low pest risk"
        weather_tip = f"Condition: {condition}, Temp: {temp}°C, Rain: {rain}mm, Alert: {alert}"

    return render_template(
        "get_advisory.html",
        crop_health=crop_health,
        color=color,
        irrigation=irrigation,
        pest_alert=pest_alert,
        weather_tip=weather_tip,
        city=city
    )


# ---------------------------------------------------------
# PREDICT
# ---------------------------------------------------------
@app.route('/predict', methods=['POST'])
def predict():
    if 'user' not in session:
        return redirect('/login')

    soil = request.form.get("soil", "loamy").lower()
    ph = float(request.form.get("ph", 6.5))
    rainfall = float(request.form.get("rainfall", 500))
    city = request.form.get("city") or session.get("city")  # fallback to default

    weather_condition, temperature, rain, weather_alert = get_weather(city)
    suitability = crop_suitability_score(soil, ph, rainfall, weather_condition)


    irrigation = "Every 3 days"
    if soil == "sandy":
        irrigation = "Every 2 days"
    elif soil == "black":
        irrigation = "Every 4 days"

    fertilizer = "Balanced NPK"
    if ph < 6.5:
        fertilizer = "Add lime"
    elif ph > 7.5:
        fertilizer = "Add organic matter"

    crop = "Wheat"
    if rainfall > 800:
        crop = "Rice"
    elif rainfall < 300:
        crop = "Millets"

    # Safe get commodity
    commodity = request.form.get("commodity", "Wheat")
    market_data = get_market_rates(commodity)

    img = request.files.get("image")
    if img and img.filename:
        os.makedirs("uploads", exist_ok=True)
        path = os.path.join("uploads", img.filename)
        img.save(path)
        disease, confidence, advice = classify_leaf(path)
    else:
        disease, confidence, advice = "No image", 0, "Upload leaf image"

    return render_template(
        "result.html",
        irrigation=irrigation,
        fertilizer=fertilizer,
        recommended_crop=crop,
        disease=disease,
        confidence=confidence,
        advice=advice,
        weather_condition=weather_condition,
        temperature=temperature,
        rain_chance=rain,
        weather_alert=weather_alert,
        market_data=market_data,
        commodity=commodity,
        suitability=suitability

    )

# ---------------------------------------------------------
# WEATHER ALERTS
# ---------------------------------------------------------
@app.route('/alerts', methods=['GET', 'POST'])
def alerts():
    if 'user' not in session:
        return redirect('/login')

    weather = None
    alerts = []

    if request.method == "POST":
        city = request.form.get("city")
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
        data = requests.get(url).json()

        if data.get("cod") != 200:
            return render_template("alerts.html", error="City not found")

        weather = {
            "temp": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "condition": data["weather"][0]["description"].title()
        }

        condition = data["weather"][0]["main"]

        if condition == "Rain":
            alerts.append({
                "event": "Rain Alert",
                "description": "Rain expected. Avoid irrigation today."
            })
        elif condition == "Thunderstorm":
            alerts.append({
                "event": "Storm Alert",
                "description": "Thunderstorm expected. Secure crops."
            })
        elif weather["temp"] > 35:
            alerts.append({
                "event": "Heat Alert",
                "description": "High temperature. Increase irrigation."
            })
        else:
            alerts.append({
                "event": "Normal Weather",
                "description": "Weather is suitable for farming."
            })

    return render_template("alerts.html", weather=weather, alerts=alerts)

# ---------------------------------------------------------
# MARKET RATES
# ---------------------------------------------------------
@app.route('/market_rates', methods=['GET', 'POST'])
def market_rates():
    if 'user' not in session:
        return redirect('/login')

    rates = []
    if request.method == 'POST':
        crop = request.form.get('crop', 'Wheat')
        rates = get_market_rates(crop)

    return render_template("market_rates.html", rates=rates)

# ---------------------------------------------------------
# DAILY ADVISORY
# ---------------------------------------------------------
@app.route('/daily_advisory')
def daily_advisory():
    if 'user' not in session:
        return redirect('/login')

    city = session.get("city")
    if not city:
        return "Default city not set. Please contact admin."

    condition, temp, rain, alert = get_weather(city)

    if temp == "N/A":
        crop_health = "Weather data unavailable"
        color = "#ccc"
        irrigation = "N/A"
        pest_alert = "N/A"
        weather_tip = alert
    else:
        if temp > 35:
            crop_health = "⚠️ Heat Stress"
            color = "#ff6b6b"
            irrigation = "Increase watering frequency"
        elif temp < 20:
            crop_health = "❄️ Cold Stress"
            color = "#4d79ff"
            irrigation = "Water normally"
        else:
            crop_health = "🌱 Healthy"
            color = "#2d7a2d"
            irrigation = "Water as needed"

        pest_alert = "High risk of fungal pests" if rain > 5 else "Low pest risk"
        weather_tip = f"Condition: {condition}, Temp: {temp}°C, Rain: {rain}mm, Alert: {alert}"

    return render_template(
        "daily_advisory.html",
        crop_health=crop_health,
        color=color,
        irrigation=irrigation,
        pest_alert=pest_alert,
        weather_tip=weather_tip,
        city=city
    )
# ---------------------------------------------------------
# FEEDBACK SYSTEM
# ---------------------------------------------------------
# Route for users to submit feedback
@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        username = request.form.get('username')
        feedback_text = request.form.get('feedback')

        if username and feedback_text and feedback_text.strip() != "":
            save_feedback(username, feedback_text)
            flash('Feedback submitted successfully!', 'success')
            return redirect(url_for('feedback'))
        else:
            flash('Please enter your name and feedback', 'error')
            return render_template('feedback.html')

    return render_template('feedback.html')

# Admin route to view all feedback
@app.route('/admin/feedback')
def admin_feedback():
    try:
        with open(FEEDBACK_FILE, 'r') as f:
            feedback_list = json.load(f)
    except FileNotFoundError:
        feedback_list = []

    return render_template('admin_feedback.html', feedbacks=feedback_list)




# ---------------------------------------------------------
# RUN
# ---------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
