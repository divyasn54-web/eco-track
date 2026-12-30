import requests
urls=['https://via.placeholder.com/600x400.png?text=Bamboo+Toothbrush','https://via.placeholder.com/600x400.png?text=Shopping+Bags']
for url in urls:
    r=requests.get(url)
    print(url, r.status_code, r.headers.get('content-type'))
