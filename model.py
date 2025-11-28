import pandas as pd
import numpy as np
import pickle as pk
import streamlit as st
import hashlib
import sqlite3
from datetime import datetime


# Initialize SQLite database
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT PRIMARY KEY, 
                  password TEXT NOT NULL,
                  created_date TEXT NOT NULL)''')
    conn.commit()
    conn.close()


# Hash password
def hash_password(password):
    return hashlib.sha256(str.encode(password)).hexdigest()


# Check if username exists
def user_exists(username):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE username=?', (username,))
    result = c.fetchone()
    conn.close()
    return result is not None


# Add new user
def add_user(username, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    hashed_pw = hash_password(password)
    created_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('INSERT INTO users (username, password, created_date) VALUES (?, ?, ?)',
              (username, hashed_pw, created_date))
    conn.commit()
    conn.close()


# Verify login
def verify_login(username, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    hashed_pw = hash_password(password)
    c.execute('SELECT username FROM users WHERE username=? AND password=?',
              (username, hashed_pw))
    result = c.fetchone()
    conn.close()
    return result is not None


# Initialize session state
def init_session_state():
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'username' not in st.session_state:
        st.session_state.username = None
    if 'show_signup' not in st.session_state:
        st.session_state.show_signup = False
    if 'show_result' not in st.session_state:
        st.session_state.show_result = False
    if 'predicted_price' not in st.session_state:
        st.session_state.predicted_price = 0


# Login page
def login_page():
    st.subheader("Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Login"):
            if verify_login(username, password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.success("Logged in successfully!")
                st.experimental_rerun()
            else:
                st.error("Invalid username or password")
    with col2:
        if st.button("Sign Up Instead"):
            st.session_state.show_signup = True
            st.experimental_rerun()


# Sign up page
def signup_page():
    st.subheader("Sign Up")
    new_username = st.text_input("Choose Username")
    new_password = st.text_input("Choose Password", type="password")
    confirm_password = st.text_input("Confirm Password", type="password")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Sign Up"):
            if new_password != confirm_password:
                st.error("Passwords do not match")
            elif user_exists(new_username):
                st.error("Username already exists")
            else:
                add_user(new_username, new_password)
                st.success("Account created successfully! Please login.")
                st.session_state.show_signup = False
                st.experimental_rerun()
    with col2:
        if st.button("Login Instead"):
            st.session_state.show_signup = False
            st.experimental_rerun()


# Car prediction input form
def car_prediction_page():
    model = pk.load(open('model.pkl', 'rb'))
    cars_data = pd.read_csv('Cardetails.csv')

    def get_brand_name(car_name):
        car_name = car_name.split(' ')[0]
        return car_name.strip()

    cars_data['name'] = cars_data['name'].apply(get_brand_name)

    st.header(f'Car Price Prediction Model - Welcome {st.session_state.username}!')
    if st.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.experimental_rerun()

    name = st.selectbox('Select Car Brand', cars_data['name'].unique())
    year = st.slider('Car Manufactured Year', 1994, 2024)
    km_driven = st.slider('No of kms Driven', 11, 200000)
    fuel = st.selectbox('Fuel type', cars_data['fuel'].unique())
    seller_type = st.selectbox('Seller type', cars_data['seller_type'].unique())
    transmission = st.selectbox('Transmission type', cars_data['transmission'].unique())
    owner = st.selectbox('Owner type', cars_data['owner'].unique())
    mileage = st.slider('Car Mileage (kmpl)', 10, 40)
    engine = st.slider('Engine CC', 700, 5000)
    max_power = st.slider('Max Power (BHP)', 0, 400)
    seats = st.slider('No of Seats', 4, 10)

    if st.button("Predict"):
        input_data_model = pd.DataFrame(
            [[name, year, km_driven, fuel, seller_type, transmission, owner, mileage, engine, max_power, seats]],
            columns=['name', 'year', 'km_driven', 'fuel', 'seller_type', 'transmission', 'owner', 'mileage', 'engine',
                     'max_power', 'seats'])

        input_data_model['owner'].replace(['First Owner', 'Second Owner', 'Third Owner',
                                           'Fourth & Above Owner', 'Test Drive Car'],
                                          [1, 2, 3, 4, 5], inplace=True)
        input_data_model['fuel'].replace(['Diesel', 'Petrol', 'LPG', 'CNG'], [1, 2, 3, 4], inplace=True)
        input_data_model['seller_type'].replace(['Individual', 'Dealer', 'Trustmark Dealer'], [1, 2, 3], inplace=True)
        input_data_model['transmission'].replace(['Manual', 'Automatic'], [1, 2], inplace=True)
        input_data_model['name'].replace(['Maruti', 'Skoda', 'Honda', 'Hyundai', 'Toyota', 'Ford', 'Renault',
                                          'Mahindra', 'Tata', 'Chevrolet', 'Datsun', 'Jeep', 'Mercedes-Benz',
                                          'Mitsubishi', 'Audi', 'Volkswagen', 'BMW', 'Nissan', 'Lexus',
                                          'Jaguar', 'Land', 'MG', 'Volvo', 'Daewoo', 'Kia', 'Fiat', 'Force',
                                          'Ambassador', 'Ashok', 'Isuzu', 'Opel'],
                                         list(range(1, 32)), inplace=True)

        car_price = model.predict(input_data_model)
        st.session_state.predicted_price = int(car_price[0])
        st.session_state.show_result = True
        st.experimental_rerun()


# Result display page
def result_page():
    st.header("Prediction Result")
    st.success(f"Estimated Car Price: ₹ {st.session_state.predicted_price:,}")

    if st.button("Back to Home"):
        st.session_state.show_result = False
        st.experimental_rerun()


# Main app
def main():
    st.title("Car Price Prediction System")

    init_db()
    init_session_state()

    if st.session_state.logged_in:
        if st.session_state.show_result:
            result_page()
        else:
            car_prediction_page()
    else:
        if st.session_state.show_signup:
            signup_page()
        else:
            login_page()


if __name__ == '__main__':
    main()
