import requests
from bs4 import BeautifulSoup
import csv
import time
import argparse
import re

def scrape_dream_symbol(url):
    print(f"Scraping {url} ...")
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Request failed for {url}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    
    # Remove script and style elements
    for script in soup(["script", "style"]):
        script.decompose()

    entries = []
    
    # Get all text content
    text_content = soup.get_text()
    lines = [line.strip() for line in text_content.split('\n') if line.strip()]
    
    current_title = None
    current_desc = []
    in_dream_content = False
    
    for i, line in enumerate(lines):
        # Skip navigation and website elements
        if any(skip_word in line.lower() for skip_word in [
            'search dictionary', 'common dreams', 'dream enhancers', 
            'contact', 'registered with', 'copyright', 'trademark',
            'can\'t find what', 'please try searching', 'dream themes menu'
        ]):
            continue
        
        # Skip alphabet navigation (A B C D E F...)
        if re.match(r'^[A-Z]\s*$', line) or re.match(r'^[A-Z]\s+[A-Z]\s+[A-Z]', line):
            continue
            
        # Skip theme categories
        if line in ['Alphabet & Letters', 'Animals', 'Birds', 'Body Parts', 'Bugs', 'Cars & Vehicles',
                   'Clothing', 'Colors', 'Countries & Cities', 'Directions', 'Emotions', 'Food',
                   'Hair', 'Holidays', 'Houses & Buildings', 'Medical', 'Money', 'Music',
                   'Nightmares', 'Numbers', 'People', 'Planets', 'Race & Skin Color', 'School',
                   'Sex', 'Shapes', 'Spiritual', 'Sports & Exercise', 'Technology', 'Time',
                   'Water', 'Weapons', 'Websites']:
            continue
        
        # Look for potential dream symbol titles (short lines that could be titles)
        if (len(line) < 50 and 
            not line.lower().startswith('to dream') and 
            not line.endswith('.') and
            len(line.split()) <= 5 and
            not any(char in line for char in ['|', '---', 'TOP']) and
            line.strip() != ''):
            
            # Save previous entry if it exists
            if current_title and current_desc:
                description = ' '.join(current_desc).strip()
                # Clean up the description
                description = re.sub(r'\s+', ' ', description)
                if description and len(description) > 20:
                    entries.append((current_title, description, url))
                    print(f"  Found: {current_title}")
            
            current_title = line.strip()
            current_desc = []
            in_dream_content = True
            
        elif current_title and in_dream_content:
            # This line might be part of the description
            if (line.lower().startswith('to dream') or 
                'dream' in line.lower() or 
                len(line) > 50 or
                line.endswith('.')):
                current_desc.append(line)
            elif line and not any(skip in line.lower() for skip in ['top', '|', '---']):
                current_desc.append(line)
    
    # Don't forget the last entry
    if current_title and current_desc:
        description = ' '.join(current_desc).strip()
        description = re.sub(r'\s+', ' ', description)
        if description and len(description) > 20:
            entries.append((current_title, description, url))
            print(f"  Found: {current_title}")
    
    print(f"Total entries found: {len(entries)}")
    return entries

def scrape_alphabetical_page(url):
    """Scrape alphabetical listing pages (a.html, b.html, etc.)"""
    print(f"Scraping alphabetical page {url} ...")
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Request failed for {url}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    
    # Look for links to individual dream symbols
    entries = []
    links = soup.find_all('a', href=True)
    
    for link in links:
        href = link.get('href')
        if href and 'search.php?q=' in href:
            # This is likely a dream symbol link
            symbol_name = link.get_text().strip()
            if symbol_name and len(symbol_name) < 50:
                # Construct full URL if it's relative
                if href.startswith('/'):
                    full_url = 'https://www.dreambible.com' + href
                elif href.startswith('search.php'):
                    full_url = 'https://www.dreambible.com/' + href
                else:
                    full_url = href
                
                print(f"  Found symbol link: {symbol_name} -> {full_url}")
                # We could scrape each symbol individually here, but for now just collect the links
                entries.append((symbol_name, f"Link to dream symbol: {full_url}", url))
    
    if not entries:
        print("  No symbol links found, treating as content page...")
        return scrape_dream_symbol(url)
    
    print(f"Found {len(entries)} symbol links")
    return entries

def save_to_csv(filename, data):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "Description", "Source URL"])
        for row in data:
            writer.writerow(row)

def main():
    parser = argparse.ArgumentParser(description="Dream Symbol Scraper")
    parser.add_argument("--output", default="dream_symbols.csv", help="Output CSV file name")
    parser.add_argument("--delay", type=float, default=2.0, help="Delay between requests in seconds")
    parser.add_argument("--url-file", required=True, help="File containing list of URLs to scrape")
    parser.add_argument("--mode", choices=['symbols', 'alphabetical'], default='symbols', 
                       help="Scraping mode: 'symbols' for individual dream symbol pages, 'alphabetical' for listing pages")
    args = parser.parse_args()

    try:
        with open(args.url_file, "r", encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Error: URL file '{args.url_file}' not found.")
        return
    except Exception as e:
        print(f"Error reading URL file: {e}")
        return

    if not urls:
        print("No URLs found in the file.")
        return

    print(f"Starting to scrape {len(urls)} URLs in {args.mode} mode...")
    all_entries = []

    for i, url in enumerate(urls, 1):
        print(f"\n--- Processing URL {i}/{len(urls)} ---")
        
        if args.mode == 'alphabetical':
            entries = scrape_alphabetical_page(url)
        else:
            entries = scrape_dream_symbol(url)
            
        all_entries.extend(entries)
        
        if i < len(urls):  # Don't delay after the last URL
            print(f"Waiting {args.delay} seconds before next request...")
            time.sleep(args.delay)

    print(f"\n--- Scraping Complete ---")
    print(f"Total entries collected: {len(all_entries)}")
    
    if all_entries:
        save_to_csv(args.output, all_entries)
        print(f"Data saved to: {args.output}")
        
        # Show first few entries as preview
        print("\nFirst few entries:")
        for i, (title, desc, url) in enumerate(all_entries[:3]):
            print(f"{i+1}. {title}: {desc[:100]}...")
    else:
        print("No data was scraped from any of the URLs.")

if __name__ == "__main__":
    main()
