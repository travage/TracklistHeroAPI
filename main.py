from flask import Flask, request, jsonify
from bs4 import BeautifulSoup
from latest_user_agents import get_random_user_agent
import requests
import os


def create_app():
    app = Flask(__name__)

    # Grab most up to date user agent to avoide bot detection
    user_agent = get_random_user_agent()
    headers = {"User-Agent": user_agent}

    @app.post("/search")    # Testing address is http://127.0.0.1:5000/search
    def search():
        try:
            # Extracts search terms from form data
            search_terms = request.form.get('search_terms')
            # Main 1001Tracklist URL for conducting searches
            url = 'https://www.1001tracklists.com/search/result.php'
            payload = {
                'main_search': search_terms,
                'search_selection': '9'
            }

            html_response = requests.post(url, data=payload, headers=headers).text
            beautiful_soup = BeautifulSoup(html_response, 'lxml')

            search_results = {}
            result_num = 1
            # Grab all rows of the results page
            search_row = beautiful_soup.find_all('div', class_='bItm action oItm')
            # Fill the dict with all the results
            for row in search_row:
                title = row.select_one('.bTitle').text.strip()
                link = row.find('a').get('href')
                date = row.find("div", attrs={"title": "tracklist date"}).text.strip()
                search_results[result_num] = [title, link, date]
                result_num += 1

            if not search_results:
                return jsonify({"message": "No results found."}), 404
            else:
                return jsonify(search_results)

        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
    return app



if __name__ == "__main__":
    create_app().run(debug=True)
