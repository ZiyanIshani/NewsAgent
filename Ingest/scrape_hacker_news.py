import time
import requests
import json


class HackerNewsScraper:
    def __init__(self):
        self.base = "https://hacker-news.firebaseio.com/v0"

    def scrape(self, limit=20):
        response = requests.get(f"{self.base}/topstories.json",timeout=10)
        info = {"titles": [], "urls": []}
        if response.status_code == 200:
            story_ids = response.json()
            for id in story_ids[:limit]:
                story_response = requests.get(f"{self.base}/item/{id}.json",timeout=10)
                if story_response.status_code == 200:
                    story = story_response.json()
                    info["titles"].append(story.get("title"))
                    info["urls"].append(story.get("url"))
                    time.sleep(0.3)
        cleaned_info = {}
        for i in range(len(info["titles"])):
            cleaned_info[i] = {
                "title": info["titles"][i],
                "url": info["urls"][i]
            }
        return cleaned_info


if __name__ == "__main__":
    scraper = HackerNewsScraper()
    scraper.scrape()
