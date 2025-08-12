import requests
import time

class ArxivScraper:
    def __init__(self):
        self.base = "http://export.arxiv.org/api/query"
        self.categories = ["cs.LG", "cs.AI", "stat.ML", "math.OC"]
