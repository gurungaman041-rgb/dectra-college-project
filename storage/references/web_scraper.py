import requests
from bs4 import BeautifulSoup

# Send HTTP GET request to target URL
url = 'https://example.com/articles'
headers = {'User-Agent': 'Mozilla/5.0'}
response = requests.get(url, headers=headers)

if response.status_code == 200:
    soup = BeautifulSoup(response.text, 'html.parser')
    titles = [h2.get_text(strip=True) for h2 in soup.find_all('h2')]
    print(f'Found {len(titles)} headings')
    for idx, title in enumerate(titles, 1):
        print(f'{idx}. {title}')
