from flask import Flask, request, jsonify
from bs4 import BeautifulSoup
from latest_user_agents import get_random_user_agent
import requests
import os


def tracklisthero_api():
    # app = Flask(__name__)

    # Grab most up to date user agent to avoide bot detection
    user_agent = get_random_user_agent()
    print(user_agent)



if __name__ == "__main__":
    tracklisthero_api()
