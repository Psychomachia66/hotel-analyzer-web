import requests
import json
import time
import random
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
from datetime import datetime
import os


def get_dynamic_headers():
    client_id = str(uuid.uuid4()).upper()
    cid = str(uuid.uuid4())
    guid = str(uuid.uuid4())
    
    return {
        'Accept': 'application/json',
        'Accept-Encoding': 'gzip, deflate, br',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Content-Type': 'application/json',
        'Origin': 'https://hotels.ctrip.com',
        'Referer': 'https://hotels.ctrip.com/',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Client-ID': client_id,
        'cid': cid,
        'guid': guid,
    }


def fetch_comments_page(hotel_id: int, page_index: int):
    url = "https://m.ctrip.com/restapi/soa2/33278/getHotelCommentList"

    payload = {
        "hotelId": hotel_id,
        "pageIndex": page_index,
        "pageSize": 20,
        "repeatComment": 1,
        "needStaticInfo": False,
        "functionOptions": [
            "integratedTopComment",
            "ctripIntegratedExpediaTaList"
        ],
        "filterInfo": [],                              
        "orderBy": 1,                                  
        "head": {
            "platform": "PC",
            "cver": "8.8.0",
            "cid": str(uuid.uuid4()),
            "bu": "HBU",
            "group": "ctrip",
            "aid": "200000",
            "sid": "900000",
            "locale": "zh-CN",
            "timezone": "8",
            "currency": "CNY",
            "pageId": "106501",
            "vid": "".join([str(random.randint(0,9)) for _ in range(19)]),
            "guid": str(uuid.uuid4()),
            "isSSR": False,
            "extension": [
                {"name": "hotelId", "value": str(hotel_id)},
                {"name": "pageId", "value": "106501"}
            ]
        }
    }

    headers = get_dynamic_headers()

    for attempt in range(5):
        try:
            time.sleep(random.uniform(0.6, 2.0))
            resp = requests.post(url, json=payload, headers=headers, timeout=20)
            if resp.status_code != 200:
                time.sleep(3)
                continue

            data = resp.json()
            comment_list = data.get("data", {}).get("commentList", [])

            if not comment_list and page_index <= 3:
                print(f"酒店{hotel_id} 第{page_index}页为空，已停止后续抓取")
                return []

            page_comments = []
            for item in comment_list:
                if not isinstance(item, dict):
                    continue
                page_comments.append({
                    "hotelId": hotel_id,
                    "content": item.get("content", "").strip(),
                    "rating": item.get("rating", 0),
                    "createDate": item.get("createDate", ""),
                    "isHelpful": item.get("usefulCount", 0),
                    "replyContent": item.get("replyContent", "")
                })

            print(f"酒店{hotel_id} 第{page_index}页 → {len(page_comments)} 条")
            return page_comments

        except Exception as e:
            if attempt == 0:
                print(f"酒店{hotel_id} 第{page_index}页 异常: {e}")
            time.sleep(random.uniform(4, 8))

    return []


def fetch_hotel_all_comments(
    hotel_id: int,
    max_pages: int = 300,
    hotel_basic_info: dict = None,
    output_file: str = None
):
    """
    抓取酒店全部评论，并直接保存到 output_file（如果提供）
    """
    print(f"\n开始抓取酒店 {hotel_id} 的全部评论（最多 {max_pages} 页）")
    all_comments = []

    # 并发抓取每页评论
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(fetch_comments_page, hotel_id, p): p for p in range(1, max_pages + 1)}

        consecutive_empty = 0
        for future in tqdm(as_completed(futures), total=len(futures), desc=f"酒店 {hotel_id}", leave=False):
            comments = future.result()
            if comments:
                all_comments.extend(comments)
                consecutive_empty = 0
            else:
                consecutive_empty += 1
                if consecutive_empty >= 3 and len(all_comments) > 20:
                    print(f"酒店{hotel_id} 连续3页为空，提前结束抓取")
                    break

    # 构造最终数据结构
    result = {
        "hotelId": str(hotel_id),
        "fetchTime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "totalComments": len(all_comments),
    }

    # 如果提供了基础信息，就合并
    if hotel_basic_info:
        result.update({
            "hotelName": hotel_basic_info.get("hotelName", "未知酒店"),
            "hotelNameEn": hotel_basic_info.get("hotelNameEn", ""),
            "star": hotel_basic_info.get("star", "0"),
            "starText": hotel_basic_info.get("starText", ""),
            "address": hotel_basic_info.get("address", ""),
            "score": hotel_basic_info.get("score", "0"),
            "commentCount": hotel_basic_info.get("commentCount", 0),
            "images": hotel_basic_info.get("images", []),
        })

    result["comments"] = all_comments

    # ===== 关键：如果传了 output_file，就在这里直接保存 =====
    if output_file:
        os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"保存成功 → {output_file} （共 {len(all_comments)} 条评论）")
        except Exception as e:
            print(f"保存失败 {output_file}: {e}")

    return result

# Remove the if __name__ == "__main__" block as this is now a module
