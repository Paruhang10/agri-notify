from flask import Flask, render_template, request, redirect, session
import mysql.connector

app = Flask(__name__)  
app.secret_key = 'agrinotify123'                # needed for session

# Connect to MySQL database (make sure XAMPP is running)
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
        # Get data from form
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']  
        location = request.form['location']

        # Save to database
        cursor = db.cursor()
        cursor.execute("INSERT INTO users (name, email, password, location) VALUES (%s, %s, %s, %s)",
                      (name, email, password, location))
        db.commit()

        return redirect('/login')

    return render_template('register.html')

# Login page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Get data from form
        email = request.form['email']
        password = request.form['password']

        # Check if user exists in database
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()

        if user:
            # Save user in session
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            return redirect('/dashboard')  # go to dashboard
        else:
            return render_template('login.html', error="Invalid email or password!")

    return render_template('login.html')

# Dashboard page
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

# Start the website
if __name__ == '__main__':
    app.run(debug=True)