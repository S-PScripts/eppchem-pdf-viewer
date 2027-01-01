# This was designed for the AQA GCSE German Revision Guide
# Other PDFs on Pearson Revise Online may vary

import os
import requests
from pypdf import PdfWriter
from selenium import webdriver

# Configuration
OUTPUT_PDF = "full_revision_guide.pdf"
TEMP_DIR = "temp_pdfs"

def main():
    options = webdriver.ChromeOptions()
    options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
    
    print("Launching browser...")
    driver = webdriver.Chrome(options=options)
    driver.get("https://reviseonline.pearson.com/")
    
    print("=" * 60)
    print("1. Log in to your account in the opened browser window.")
    print("2. Open your revision guide table of contents.")
    print("=" * 60)
    
    input("👉 Press **Enter** here once you are on the table of contents.")

    print("Automating chapter navigation to capture all signed URLs...")
    
    # Automatically find and click all chapter elements (like 'Clothing and fashion') in the UI
    # This triggers the browser to fetch the signed PDF URLs without you clicking manually.
    pdf_urls = []
    
    # Execute the chapter navigation JavaScript
    print("Automating chapter navigation...")

    driver.switch_to.frame(0)
    driver.set_script_timeout(180)

    result = driver.execute_async_script("""
const done = arguments[0];

async function clickAllPearsonPages() {
    const normalPages = Array.from(document.querySelectorAll('span[title]'))
        .filter(el => {
            const title = el.getAttribute('title');
            const text = el.innerText.trim().toLowerCase();

            if (!title || text.includes('sign out') ||
                text.includes('log out') || text.includes('account') ||
                text.includes('help')) {
                return false;
            }

            return el.offsetParent !== null;
        });

    const specialPages = Array.from(document.querySelectorAll('[title]'))
        .filter(el => {
            const title = el.getAttribute('title')?.trim().toLowerCase();

            if (!title || el.offsetParent === null) return false;

            return title.includes('topic overview') ||
                   title.includes('acknowledgement') ||
                   title.includes('acknowledgment');
        });

    const items = [...new Set([...normalPages, ...specialPages])];

    const clicked = [];
    const failed = [];

    for (let i = 0; i < items.length; i++) {
        try {
            items[i].scrollIntoView({
                behavior: 'smooth',
                block: 'center'
            });

            items[i].click();

            clicked.push(items[i].getAttribute('title'));

            await new Promise(resolve => setTimeout(resolve, 500));
        } catch (e) {
            failed.push({
                title: items[i].getAttribute('title'),
                error: String(e)
            });
        }
    }

    done({
        regularPages: normalPages.length,
        specialPages: specialPages.length,
        totalItems: items.length,
        clicked: clicked.length,
        failed: failed
    });
}

clickAllPearsonPages();
    """)

    print(f"Regular pages: {result['regularPages']}")
    print(f"Special pages: {result['specialPages']}")
    print(f"Total entries: {result['totalItems']}")
    print(f"Clicked: {result['clicked']}")
    print(f"Failed: {len(result['failed'])}")

    # Grab current performance logs
    logs = driver.get_log('performance')

    pdf_requests = []

    for entry in logs:
     try:
        message = json.loads(entry['message'])['message']

        if message['method'] == 'Network.requestWillBeSent':
            url = message['params']['request']['url']

            if 'resource-repository.pearson.com' in url:
                pdf_requests.append(url)

     except Exception:
        continue

    print("Pearson requests:", len(pdf_requests))
    for url in pdf_requests:
     print(url.split('?')[0])

    pdf_urls = pdf_requests

    if not pdf_urls:
        print("[!] No URLs captured. Exiting.")
        driver.quit()
        return
            
    print(f"Captured {len(pdf_urls)} signed URLs via automated navigation.")

    os.makedirs(TEMP_DIR, exist_ok=True)
    writer = PdfWriter()
    downloaded_files = []
    
    session = requests.Session()
    for cookie in driver.get_cookies():
        session.cookies.set(cookie['name'], cookie['value'])
        
    try:
        for i, url in enumerate(pdf_urls):
            filename = os.path.join(TEMP_DIR, f"part_{i:03d}.pdf")
            print(f"Downloading [{i+1}/{len(pdf_urls)}]: {url}")
            
            response = session.get(url, timeout=30)
            response.raise_for_status()
            
            with open(filename, 'wb') as pf:
                pf.write(response.content)
                
            downloaded_files.append(filename)
            writer.append(filename)
            
        print(f"Saving merged PDF to {OUTPUT_PDF}...")
        writer.write(OUTPUT_PDF)
        print("Successfully created the full PDF!")
        
    except Exception as e:
        print(f"Error during download/merge: {e}")
    finally:
        driver.quit()
        writer.close()
        for file in downloaded_files:
            if os.path.exists(file):
                os.remove(file)
        if os.path.exists(TEMP_DIR):
            os.rmdir(TEMP_DIR)

if __name__ == '__main__':
    import json
    main()
