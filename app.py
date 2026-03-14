from flask import Flask, render_template, request, redirect, session
import mysql.connector
import requests

app = Flask(__name__)
app.secret_key = 'agrinotify123'

API_KEY = "d766616b891f968f7f0624c995ec529e"

# Database connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="agri_notify"
)

# Home page
@app.route('/')
def home():
    return render_template('home.html')

# Register page
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        location = request.form['location']
        crop_name = request.form['crop_name']  

        # Save user
        cursor = db.cursor()
        cursor.execute("INSERT INTO users (name, email, password, location) VALUES (%s, %s, %s, %s)",
                      (name, email, password, location))
        db.commit()

        # Save crop
        user_id = cursor.lastrowid  # get new user id
        cursor.execute("INSERT INTO user_crops (user_id, crop_name, planting_date) VALUES (%s, %s, CURDATE())",
                      (user_id, crop_name))
        db.commit()

        return redirect('/login')
    return render_template('register.html')

# Login page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()
        if user:
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            session['user_location'] = user[4]
            return redirect('/dashboard')
        else:
            return render_template('login.html', error="Invalid email or password!")
    return render_template('login.html')

# Weather function
def get_weather(location):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={location},NP&appid={API_KEY}&units=metric"
    response = requests.get(url)
    return response.json()
   
    response = requests.get(url)
    return response.json()

# Alert algorithm
def check_alerts(temperature, humidity, rainfall):
    alerts = []
    if temperature < 2:
        alerts.append({'type': 'Frost Warning', 'message': 'Temperature below 2°C! Protect your crops tonight!', 'severity': 'High'})
    if temperature > 35:
        alerts.append({'type': 'Heat Stress', 'message': 'Temperature above 35°C! Water your crops immediately!', 'severity': 'High'})
    if humidity > 90:
        alerts.append({'type': 'Disease Risk', 'message': 'Humidity above 90%! Check for fungal infection!', 'severity': 'Medium'})
    if rainfall > 50:
        alerts.append({'type': 'Heavy Rain', 'message': 'Heavy rainfall expected! Delay irrigation today!', 'severity': 'Medium'})
    return alerts

# Dashboard page
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    
    location = session.get('user_location', 'Kathmandu')
    weather_data = get_weather(location)

     # Check if API returned valid data
    if 'main' not in weather_data:
        return render_template('dashboard.html',
            city=location,
            temperature='N/A',
            humidity='N/A',
            rainfall=0,
            description='Weather data not available',
            alerts=[],
            forecast=[],
            user_name=session['user_name']
        )

    temperature = weather_data['main']['temp']
    humidity = weather_data['main']['humidity']
    rainfall = weather_data.get('rain', {}).get('1h', 0)
    description = weather_data['weather'][0]['description']
    city = weather_data['name']
    alerts = check_alerts(temperature, humidity, rainfall)
    cursor = db.cursor()
    for alert in alerts:
        cursor.execute(
            "INSERT INTO alerts (user_id, alert_type, message, severity) VALUES (%s, %s, %s, %s)",
            (session['user_id'], alert['type'], alert['message'], alert['severity'])
        )
    db.commit()
    forecast = get_forecast(location)
    return render_template('dashboard.html',
        city=city,
        temperature=temperature,
        humidity=humidity,
        rainfall=rainfall,
        description=description,
        alerts=alerts,
        forecast=forecast,
        user_name=session['user_name']
    )

# 5 day forecast 
def get_forecast(location):
    url = f"http://api.openweathermap.org/data/2.5/forecast?q={location}&appid={API_KEY}&units=metric"
    response = requests.get(url)
    data = response.json()
    
    forecast = []
    if 'list' in data:
        # Get one forecast per day (every 8th item = 24 hours)
        for item in data['list'][::8]:
            forecast.append({
                'date': item['dt_txt'][:10],  # just the date
                'temp': round(item['main']['temp']),
                'description': item['weather'][0]['description']
            })
    return forecast[:5]  # only 5 days

# Alerts page
@app.route('/alerts')
def alerts():
    if 'user_id' not in session:
        return redirect('/login')
    cursor = db.cursor()
    cursor.execute("SELECT * FROM alerts WHERE user_id=%s ORDER BY created_at DESC", (session['user_id'],))
    alerts = cursor.fetchall()
    return render_template('alerts.html', alerts=alerts)

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# Run app
if __name__ == '__main__':
    app.run(debug=True)