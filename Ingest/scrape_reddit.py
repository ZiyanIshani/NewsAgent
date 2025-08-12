import requests
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv
import os 
import time

load_dotenv()
#print("DEBUG - client_id:", os.getenv("REDDIT_CLIENT_ID"))
class RedditScraper:

    def __init__(self, subreddit):
        self.subreddits =  [
        # Core AI/ML (research + discussion)
        "MachineLearning", "artificial", "DeepLearning", "GenerativeAI",
        "localLLaMA", "LanguageModels",

        # Topic-specific
        "reinforcementlearning", "computervision", "robotics",
        "LanguageTechnology",  # NLP-focused
        "StableDiffusion",     # gen art + model news

        # Papers / results / benchmarks
        "arXiv", "paperswithcode", "MLPapers",

        # Applied AI / practice
        "learnmachinelearning", "MLQuestions", "datascience",

        # MLOps / data / infra
        "mlops", "dataengineering", "bigdata", "devops",

        # Adjacent research areas often relevant to AI
        "algorithms", "computerscience",
    ]
        self.client_id = os.getenv('REDDIT_CLIENT_ID')
        self.client_secret = os.getenv('REDDIT_CLIENT_SECRET')
        self.username = os.getenv('REDDIT_USERNAME')
        self.password = os.getenv('REDDIT_PASSWORD')
        self.token = self.authenticate()

        
    def authenticate(self):
        # Authenticate with Reddit API and return the access token
        auth = HTTPBasicAuth(self.client_id, self.client_secret)
        data = {
            'grant_type': 'password',
            'username': self.username,
            'password': self.password
        }
        headers = {'User-Agent': 'RedditScraper/0.1'}
        
        response = requests.post('https://www.reddit.com/api/v1/access_token', auth=auth, data=data, headers=headers)
        
        if response.status_code == 200:
            print("Authentication successful.")
            return response.json()['access_token']
        else:
            raise Exception("Authentication failed: " + response.text)
        
    def scrape(self):
        print('Scraping subreddit:', self.subreddit)
        postData = {'text': []}

        # Use the access token to scrape data from the subreddit
        headers = {
            'Authorization': f'bearer {self.token}',
            'User-Agent': 'RedditScraper/0.1'
        }
        limit = 5
        params = {
            'limit': limit,  # Number of posts to retrieve
            't': 'day'       # Time period for the posts (e.g., 'all', 'day', 'hour', etc.)
        }

        for subreddit in self.subreddits:
            print(f"Scraping r/{subreddit}...")
            response = requests.get(f'https://oauth.reddit.com/r/{subreddit}/top', headers=headers, params=params)
            for i in range(limit):
                postData['text'].append(response.json()['data']['children'][i]['data']['selftext'])
            time.sleep(1)
        
        return postData

# if __name__ == "__main__":
#     # Example usage
#     print("Starting Reddit Scraper...")
#     scraper = RedditScraper("MachineLearning")
#     scraper.scrape()
#     print(f"Scraped data from subreddit: {scraper.subreddit}")
    