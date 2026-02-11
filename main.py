import os
import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime
from urllib.parse import urljoin

# ===== 設定 =====
BASE_URL = "https://www.release.tdnet.info/inbs/"
DISCORD_WEBHOOK_URL = "ここにdiscordWebhookのURLを入れる"
STATE_FILE = "sent_ids.txt"
YUTAI_KEYWORDS = ["優待", "株主優待"]

def get_soup(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200: return None
        r.encoding = r.apparent_encoding
        return BeautifulSoup(r.text, "html.parser")
    except:
        return None

def main():
    # 今日の日付でURLを生成 (例: I_list_001_20240206.html)
    today_str = datetime.now().strftime("%Y%m%d")
    
    # 送信済みリストの読み込み
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            sent_ids = set(f.read().splitlines())
    else:
        sent_ids = set()

    print(f"🚀 {today_str} の全ページスキャンを開始します...")

    # 最大10ページ分巡回（通常、1日10ページもあれば全開示をカバーできます）
    for page in range(1, 11):
        target_url = f"{BASE_URL}I_list_{page:03}_{today_str}.html"
        print(f"🧐 ページ {page} を確認中: {target_url}")
        
        soup = get_soup(target_url)
        if not soup:
            print("  -> ページが存在しないか、これ以上のデータはありません。")
            break

        links = soup.find_all("a", href=True)
        found_in_page = 0

        for a in links:
            href = a["href"]
            if ".pdf" in href.lower():
                # タイトル取得（リンク内になければ親のtdから）
                title = a.get_text(strip=True)
                if not title:
                    parent = a.find_parent("td")
                    title = parent.get_text(strip=True) if parent else ""

                if any(kw in title for kw in YUTAI_KEYWORDS):
                    full_url = urljoin(BASE_URL, href)
                    
                    if full_url not in sent_ids:
                        msg = f"📢 **本日分の優待検知(P{page})**\n【{title}】\n🔗 {full_url}"
                        requests.post(DISCORD_WEBHOOK_URL, json={"content": msg})
                        
                        with open(STATE_FILE, "a") as f:
                            f.write(full_url + "\n")
                        sent_ids.add(full_url)
                        print(f"  ✅ 送信完了: {title}")
                        found_in_page += 1
        
        if found_in_page == 0:
            print("  -> このページに新しい優待はありませんでした。")
        
        time.sleep(1) # サーバー負荷軽減

    print(" スキャン終了")

if __name__ == "__main__":
    main()