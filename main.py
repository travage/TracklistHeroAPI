import logging
import os

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, request
from latest_user_agents import get_random_user_agent


# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


def create_app():
    app = Flask(__name__)
    app.logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    api_key = os.getenv("API_KEY")

    @app.before_request
    def require_api_key():
        if not api_key:
            return None

        provided_key = request.headers.get("X-API-Key")
        if provided_key != api_key:
            return jsonify({"error": "Unauthorized"}), 401

    # Grab most up to date user agent to avoide bot detection
    user_agent = get_random_user_agent()
    headers = {"User-Agent": user_agent}

    # Log each request and response for debugging purposes
    @app.before_request
    def log_request():
        app.logger.info("request started method=%s path=%s", request.method, request.path)

    @app.after_request
    def log_response(response):
        app.logger.info(
            "request completed method=%s path=%s status=%s",
            request.method,
            request.path,
            response.status_code,
        )
        return response

    @app.post("/search")    # Testing address is http://127.0.0.1:5000/search
    def search():
        try:
            # Extracts search terms from form data
            search_terms = request.form.get('search_terms')
            app.logger.info("search submitted")
            # Main 1001Tracklist URL for conducting searches
            url = 'https://www.1001tracklists.com/search/result.php'
            payload = {
                'main_search': search_terms,
                'search_selection': '9'
            }

            try:
                html_response = requests.post(url, data=payload, headers=headers, timeout=10).text
            except requests.Timeout:
                app.logger.warning("search request timed out")
                return jsonify({"error": "The search service timed out. Please try again."}), 504
            except requests.RequestException as e:
                app.logger.exception("search request failed")
                return jsonify({"error": str(e)}), 500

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
                app.logger.info("search returned no results")
                return jsonify({"message": "No results found."}), 404
            else:
                app.logger.info("search returned %s results", len(search_results))
                return jsonify(search_results)

        except Exception as e:
            app.logger.exception("search handler failed")
            return jsonify({"error": str(e)}), 500
        
    @app.post("/tracklist")    # Testing address is http://127.0.0.1:5000/tracklist
    def get_tracklist():
        try:
            tracklist_url = request.form.get('url')
            app.logger.info("tracklist requested url=%s", tracklist_url)
            try:
                tracklist_html = requests.get(tracklist_url, headers=headers, timeout=10).text
            except requests.Timeout:
                app.logger.warning("tracklist request timed out")
                return jsonify({"error": "The tracklist service timed out. Please try again."}), 504
            except requests.RequestException as e:
                app.logger.exception("tracklist request failed")
                return jsonify({"error": str(e)}), 500

            soup = BeautifulSoup(tracklist_html, 'lxml')

             # Grab each row of the tracklist
            tracklist_row = soup.find_all('div', class_='tlpTog')
            # Keeps track of the row number
            counter = 1
            tracklist = {}
            for row in tracklist_row:
                # Some rows will not have HTML elements with the specified HTML classes,
                # in which case bs4 sets the variable to None.
                # Since the text is being extracted from the HTML element, an exception
                # will occur if the variable is None.
                try:
                    track_position = row.select_one('.fontXL').text.strip()
                except:
                    track_position = '-'  # No track_position means the track is part of the mashup above it

                try:
                    timestamp = row.select_one('.cue.noWrap.action.mt5').text.strip()  # Sometimes the tag is there but has no text, so timestamp = ''
                except:
                    timestamp = 'NA'

                try:
                    track = row.select_one('.trackValue').text.strip()
                except:
                    track = 'NA'

                # Captures version (edit) of the song (e.g. acapella, intro edit, etc.)
                try:
                    edit_data = row.select_one('.trackEditData').text.strip()
                except:
                    edit_data = 'NA'

                tracklist[counter] = [track_position, timestamp, track, edit_data]
                counter += 1

            app.logger.info("tracklist returned %s tracks", len(tracklist))
            return jsonify(tracklist)
            
        except Exception as e:
            app.logger.exception("tracklist handler failed")
            return jsonify({"error": str(e)}), 500
        
    return app



if __name__ == "__main__":
    # TODO: Turn off debug mode in production
    create_app().run(debug=True)
