"""
Government Scheme Scraper - Complete Version
Scrapes scheme data from myscheme.gov.in by discovering all sitemaps
Run: python scrape_schemes.py
"""

import requests
import json
import time
import os
from bs4 import BeautifulSoup

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "data", "schemes.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9",
    "Accept-Language": "en-US,en;q=0.5",
}

BASE_URL = "https://www.myscheme.gov.in"

def get_all_sitemaps():
    """Fetch all sitemap URLs from sitemap index"""
    sitemap_urls = []
    
    try:
        # Try to get sitemap index
        index_url = f"{BASE_URL}/sitemap.xml"
        print(f"Fetching sitemap index from: {index_url}")
        resp = requests.get(index_url, headers=HEADERS, timeout=10)
        
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, 'xml')
            locs = soup.find_all('loc')
            for loc in locs:
                sitemap_urls.append(loc.text.strip())
            print(f"Found {len(sitemap_urls)} sitemaps in index")
        else:
            # If no index, try sequential sitemap files
            print("No sitemap index found, trying sequential sitemap files...")
            for i in range(10):  # Try sitemap-0.xml through sitemap-9.xml
                sitemap_urls.append(f"{BASE_URL}/sitemap-{i}.xml")
                
    except Exception as e:
        print(f"Error fetching sitemap index: {e}")
        # Fallback to sequential files
        for i in range(10):
            sitemap_urls.append(f"{BASE_URL}/sitemap-{i}.xml")
    
    return sitemap_urls

def fetch_scheme_slugs_from_sitemap(sitemap_url):
    """Fetch scheme slugs from a specific sitemap"""
    slugs = []
    
    try:
        print(f"  Checking: {sitemap_url}")
        resp = requests.get(sitemap_url, headers=HEADERS, timeout=10)
        
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, 'xml')
            urls = soup.find_all('loc')
            
            for url in urls:
                url_text = url.text.strip()
                # Look for scheme URLs - they typically contain '/schemes/'
                if '/schemes/' in url_text:
                    slug = url_text.split('/schemes/')[-1].strip('/')
                    if slug and slug not in slugs:
                        slugs.append(slug)
            
            if slugs:
                print(f"    Found {len(slugs)} scheme URLs")
            else:
                print(f"    No scheme URLs found in this sitemap")
            
        return slugs
        
    except Exception as e:
        print(f"    Error: {e}")
        return []

def fetch_all_scheme_slugs():
    """Discover and fetch all scheme slugs from all sitemaps"""
    all_slugs = []
    sitemaps = get_all_sitemaps()
    
    print(f"\nChecking {len(sitemaps)} sitemap files...")
    
    for sitemap in sitemaps:
        slugs = fetch_scheme_slugs_from_sitemap(sitemap)
        all_slugs.extend(slugs)
        time.sleep(0.3)  # Polite delay
    
    # Remove duplicates
    all_slugs = list(set(all_slugs))
    print(f"\nTotal unique scheme slugs found: {len(all_slugs)}")
    
    return all_slugs

def fetch_scheme_detail(slug: str) -> dict:
    """Fetch scheme details from the webpage"""
    try:
        url = f"{BASE_URL}/schemes/{slug}"
        resp = requests.get(url, headers=HEADERS, timeout=10)
        
        if resp.status_code != 200:
            return None
        
        soup = BeautifulSoup(resp.content, 'html.parser')
        
        # Extract scheme name
        name_elem = soup.find('h1')
        name = name_elem.text.strip() if name_elem else slug.replace('-', ' ').title()
        
        # Extract description
        desc_elem = soup.find('meta', {'name': 'description'})
        description = desc_elem.get('content', '') if desc_elem else ""
        
        if not description:
            desc_elem = soup.find('p', class_=lambda c: c and 'description' in c.lower() if c else False)
            description = desc_elem.text.strip() if desc_elem else "No description available"
        
        # Extract sections
        scheme_data = {
            "name": name,
            "ministry": extract_ministry(soup),
            "category": extract_category(soup),
            "description": description,
            "eligibility": extract_section(soup, ['Eligibility', 'eligibility', 'Eligibility Criteria']),
            "benefits": extract_section(soup, ['Benefits', 'benefits', 'Scheme Benefits']),
            "documents_required": extract_section(soup, ['Documents', 'documents', 'Required Documents']),
            "how_to_apply": extract_section(soup, ['How to Apply', 'Application Process', 'how to apply']),
            "state": extract_section(soup, ['States', 'Applicable States', 'State']),
            "target_group": extract_section(soup, ['Beneficiaries', 'Target Group', 'Who can apply']),
            "income_limit": extract_section(soup, ['Income Limit', 'Annual Income']),
            "age_limit": extract_section(soup, ['Age Limit', 'Age']),
        }
        
        # Set defaults for missing fields
        defaults = {
            'state': 'All India',
            'target_group': 'All Citizens',
            'income_limit': 'Not specified',
            'age_limit': 'Not specified',
            'documents_required': 'Aadhaar card, relevant documents',
            'how_to_apply': 'Visit official website or nearest government office',
            'eligibility': 'See official website',
            'benefits': 'See official website'
        }
        
        for key, default in defaults.items():
            if not scheme_data.get(key) or scheme_data[key] == "Not found":
                scheme_data[key] = default
        
        return scheme_data
        
    except Exception as e:
        print(f"  Error: {e}")
        return None

def extract_ministry(soup):
    """Extract ministry name"""
    labels = ['Ministry', 'Nodal Ministry', 'Department']
    for label in labels:
        elem = soup.find(text=lambda t: t and label in t if t else False)
        if elem:
            parent = elem.find_parent()
            if parent:
                next_elem = parent.find_next_sibling()
                if next_elem and next_elem.name in ['dd', 'p', 'div']:
                    return next_elem.text.strip()
    return "Government of India"

def extract_category(soup):
    """Extract scheme category"""
    elem = soup.find(text=lambda t: t and 'Category' in t if t else False)
    if elem:
        parent = elem.find_parent()
        if parent:
            next_elem = parent.find_next_sibling()
            if next_elem:
                return next_elem.text.strip()
    
    # Look for category in tags/badges
    tags = soup.find_all('span', class_=lambda c: c and ('tag' in c.lower() or 'badge' in c.lower()) if c else False)
    if tags:
        return tags[0].text.strip()
    
    return "General"

def extract_section(soup, section_names):
    """Extract section content by heading"""
    for section_name in section_names:
        # Look for heading
        heading = soup.find(['h2', 'h3', 'h4'], text=lambda t: t and section_name.lower() in t.lower() if t else False)
        if heading:
            content = []
            next_elem = heading.find_next_sibling()
            while next_elem and next_elem.name not in ['h2', 'h3', 'h4']:
                if next_elem.name in ['p', 'div', 'ul', 'li']:
                    text = next_elem.text.strip()
                    if text:
                        content.append(text)
                next_elem = next_elem.find_next_sibling()
            if content:
                return ' '.join(content)
        
        # Look for dt/dd pattern
        dt = soup.find('dt', text=lambda t: t and section_name.lower() in t.lower() if t else False)
        if dt:
            dd = dt.find_next_sibling('dd')
            if dd:
                return dd.text.strip()
    
    return "Not found"

def main():
    print("=" * 55)
    print("  🇮🇳 Government Scheme Scraper — myscheme.gov.in")
    print("=" * 55)
    
    # Load existing data
    existing = []
    if os.path.exists(OUTPUT_PATH):
        with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
            existing = json.load(f)
        print(f"Found {len(existing)} existing schemes")
    
    existing_names = {s["name"] for s in existing}
    
    # Fetch all scheme slugs from sitemaps
    slugs = fetch_all_scheme_slugs()
    
    if not slugs:
        print("\n❌ No scheme slugs found in any sitemap!")
        print("   The website structure may have changed.")
        print("   Try visiting https://www.myscheme.gov.in/schemes/ directly in browser to see scheme URLs.")
        return
    
    print(f"\n📋 Found {len(slugs)} total scheme slugs")
    print(f"   First 5 slugs: {slugs[:5]}")
    
    # Fetch scheme details
    schemes = list(existing)
    failed = []
    
    print(f"\n🔍 Fetching details for {len(slugs)} schemes...\n")
    
    for i, slug in enumerate(slugs):
        print(f"[{i+1}/{len(slugs)}] {slug[:60]}", end=" ... ")
        
        scheme = fetch_scheme_detail(slug)
        
        if scheme and scheme["name"] not in existing_names:
            schemes.append(scheme)
            existing_names.add(scheme["name"])
            print(f"✅ Added: {scheme['name'][:50]}")
        elif scheme:
            print(f"⏭️  Skipped: {scheme['name'][:50]} (exists)")
        else:
            failed.append(slug)
            print("❌ Failed")
        
        # Save progress every 20 schemes
        if (i + 1) % 20 == 0:
            with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
                json.dump(schemes, f, ensure_ascii=False, indent=2)
            print(f"\n💾 Progress saved: {len(schemes)} schemes\n")
        
        time.sleep(0.5)
    
    # Final save
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(schemes, f, ensure_ascii=False, indent=2)
    
    print("\n" + "=" * 55)
    print(f"✅ Done! Total schemes: {len(schemes)}")
    print(f"❌ Failed: {len(failed)}")
    if failed:
        print(f"   Failed slugs: {failed[:10]}")
    print(f"📁 Saved to: {OUTPUT_PATH}")
    print("=" * 55)

if __name__ == "__main__":
    main()