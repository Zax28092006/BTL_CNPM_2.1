import os

from flask_sqlalchemy import SQLAlchemy
from flask import Flask
from flask_login import LoginManager
import cloudinary
app = Flask(__name__)
app.secret_key = os.urandom(32)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL",
    "mysql+pymysql://root:Mck28092006@localhost/hoteldb?charset=utf8mb4",
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True
app.config['PAGE_SIZE'] = 6

db = SQLAlchemy(app=app)
login = LoginManager(app=app)
login.init_app(app)

len_password = 100
number_of_guest_in_room = 3
extra_charge_rate = 1.75

cloudinary.config(cloud_name='k5jbeen5', api_key='294938262366938', api_secret='ojGdrqpNXuu4WUjFD_jNM0I-h3s')
