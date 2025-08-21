import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

def scrape_pdf_links(url, download_folder="pdfs", download=False):
    try:
        response = requests.get(url)
        response.raise_for_status()
    except Exception as e:
        print(f"[!] Error fetching page: {e}")
        return []

    soup = BeautifulSoup(response.content, 'html.parser')
    pdf_links = []

    for link in soup.find_all('a', href=True):
        href = link['href']
        if href.lower().endswith('.pdf'):
            full_url = urljoin(url, href)
            pdf_links.append(full_url)
            print(f"Found PDF: {full_url}")
            if download:
                download_pdf(full_url, download_folder)

    return pdf_links

def download_pdf(pdf_url, folder):
    os.makedirs(folder, exist_ok=True)
    filename = os.path.join(folder, os.path.basename(pdf_url))
    
    try:
        response = requests.get(pdf_url)
        response.raise_for_status()
        with open(filename, 'wb') as f:
            f.write(response.content)
        print(f"Downloaded: {filename}")
    except Exception as e:
        print(f"[!] Failed to download {pdf_url}: {e}")

if __name__ == "__main__":
    # Example usage
    target_url = input("Enter the URL of the webpage to scrape: ").strip()
    download_option = input("Download PDFs? (yes/no): ").strip().lower() == 'yes'
    scrape_pdf_links(target_url, download=download_option)
