
import requests
import json
import time
import random
import uuid
import os
from datetime import datetime, timedelta
import concurrent.futures
from tqdm import tqdm
import re

# ==================== 可选：随机 User-Agent（强烈推荐）====================

UA_LIST = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36',
]
def random_ua():
    return random.choice(UA_LIST)

# 全局存储
all_hotels = {}
output_dir = os.path.join("data", "hotels")
os.makedirs(output_dir, exist_ok=True)

def get_headers():
    return {
        'Accept': '*/*',
        'Accept-Encoding': 'gzip, deflate, br',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
        'Content-Type': 'application/json',
        'Origin': 'https://hotels.ctrip.com',
        'Referer': 'https://hotels.ctrip.com/',
        'User-Agent': random_ua(),
        'sec-ch-ua': '"Google Chrome";v="131", "Chromium";v="131", "Not=A?Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-site',
        'cid': str(uuid.uuid4()),
        'client-id': str(uuid.uuid4()).upper(),
        'cookie': 'Hm_lvt_a8d6737197d542432f4ff4abc6e06384=1763870697; UBT_VID=1763870697363.5068n9L5YOhn; GUID=09031057212374963633; _ga=GA1.1.783445960.1763870698; MKT_CKID=1763870697619.1kf88.t5tm; _RGUID=d3cb1a5b-b733-476e-b39f-281dc4593427; nfes_isSupportWebP=1; login_type=0; login_uid=4B94F073C6DA9F96DD83BF83413651BE; DUID=u=6710E79D5431178098E98D8772BBCB29&v=0; IsNonUser=F; AHeadUserInfo=VipGrade=5&VipGradeName=%B0%D7%D2%F8%B9%F3%B1%F6&UserName=&NoReadMessageCount=0; _udl=708D70C2B179E2F91CC5ED1C2CCE362D; ibulocale=zh_cn; cookiePricesDisplayed=CNY; _abtest_userid=5cbc58d2-65b1-49b3-9eab-0971fbb7fcb1; cticket=CF7FCFA73F70675B0D802D52C3A576FFA2A03B3B81368D114A89946E8E78C202; IBU_showtotalamt=2; Session=smartlinkcode=U130727&smartlinklanguage=zh&SmartLinkKeyWord=&SmartLinkQuary=&SmartLinkHost=; Union=AllianceID=4902&SID=130727&OUID=&createtime=1766594858&Expires=1767199657576; MKT_Pagesource=PC; _ga_5DVRDQD429=GS2.1.s1766594857$o6$g1$t1766595279$j60$l0$h1731988032; _ga_B77BES1Z8Z=GS2.1.s1766594857$o6$g1$t1766595279$j60$l0$h0; _ga_9BZF483VNQ=GS2.1.s1766594857$o6$g1$t1766595279$j60$l0$h0; _jzqco=%7C%7C%7C%7C%7C1.329611720.1763870697623.1766594857664.1766595280566.1766594857664.1766595280566.0.0.0.43.43; ibulanguage=CN; _bfa=1.1763870697363.5068n9L5YOhn.1.1766594857459.1766595280809.8.2.10650171192',

    }

def fetch_one_page(page_index: int, city_id: int, check_in: str = None, check_out: str = None):
    url = "https://m.ctrip.com/restapi/soa2/34951/fetchHotelList"

    # 默认明天入住，后天离店
    if not check_in or not check_out:
        check_in_date = datetime.now() + timedelta(days=1)
        check_out_date = check_in_date + timedelta(days=1)
    else:
        check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
        check_out_date = datetime.strptime(check_out, "%Y-%m-%d")

    payload = {
        "date": {
            "dateType": 1,
            "dateInfo": {
                "checkInDate": check_in_date.strftime("%Y%m%d"),
                "checkOutDate": check_out_date.strftime("%Y%m%d")
            }
        },
        "destination": {
            "type": 1,
            "geo": {
                "cityId": city_id,
                "countryId": 1
            },
            "keyword": {"word": ""}
        },
        "paging": {
            "pageIndex": page_index,
            "pageSize": 20,
            "pageCode": "10650171192"
        },
        "head": {
            "platform": "PC",
            "cver": "8.8.0",
            "bu": "HBU",
            "group": "ctrip",
            "locale": "zh-CN",
            "timezone": "8",
            "currency": "CNY",
            "pageId": "10650171192",
            "guid": str(uuid.uuid4()),
            "isSSR": False,
            "extension": [
                {"name": "cityId", "value": str(city_id)},
                {"name": "checkIn", "value": check_in_date.strftime("%Y/%m/%d")},
                {"name": "checkOut", "value": check_out_date.strftime("%Y/%m/%d")},
                {"name": "region", "value": "CN"},
                {"name": "channel", "value": "ctrip"}
            ]
        }
    }

    for attempt in range(6):
        try:
            session = requests.Session()
            session.headers.update(get_headers())

            resp = session.post(url, json=payload, timeout=25)
            resp.raise_for_status()
            data = resp.json()

            hotel_list = data.get("data", {}).get("hotelList", [])
            if not hotel_list and page_index == 1:
                print(f"第 {page_index} 页为空，可能被限流或参数失效")
                print("响应:", resp.text[:600])

            page_hotels = {}
            for item in hotel_list:
                info = item.get("hotelInfo", {})
                if not info:
                    continue

                summary = info.get("summary", {})
                hotel_id = str(summary.get("hotelId"))
                if not hotel_id:
                    continue

                name_info = info.get("nameInfo", {})
                star_info = info.get("hotelStar", {})
                comment_info = info.get("commentInfo", {})
                position_info = info.get("positionInfo", {})
                images_info = info.get("hotelImages", {})
                advertise_info = info.get("advertiseInfo", {})

                # 区域
                zone_names = position_info.get("zoneNames", [])
                zone = zone_names[0] if zone_names else ""

                # 坐标（百度坐标）
                lat, lng = "", ""
                for coord in position_info.get("mapCoordinate", []):
                    if coord.get("coordinateType") == 3:  # 百度坐标
                        lat = coord.get("latitude", "")
                        lng = coord.get("longitude", "")
                        break

                # 图片（最多10张）
                images = [
                    img.get("url") for img in images_info.get("multiImgs", [])
                    if img.get("url")
                ][:10]

                # 评论数量清洗 "1,234条点评" → 1234
                comment_count_str = comment_info.get("commenterNumber", "0")
                comment_count = int(re.search(r'\d+', comment_count_str.replace(',', '')).group() or 0)

                page_hotels[hotel_id] = {
                    "hotelId": hotel_id,
                    "hotelName": name_info.get("name", "未知酒店"),
                    "hotelNameEn": name_info.get("enName", ""),
                    "star": star_info.get("star", 0),                    # 整数：3=三星，4=四星，5=五星
                    "score": comment_info.get("commentScore", "0"),      # 字符串 "4.7"
                    "commentCount": comment_count,
                    "address": position_info.get("address", ""),
                    "zone": zone,
                    "positionDesc": position_info.get("positionDesc", ""),
                    "images": images,
                    "isAdHotel": advertise_info.get("isAdHotel", False),
                }

            return page_hotels

        except Exception as e:
            print(f"第 {page_index} 页 第 {attempt+1}/6 次失败: {e}")
            time.sleep(random.uniform(4, 10))

    print(f"第 {page_index} 页最终失败")
    return {}

def fetch_hotels(city_id: int = 1,
                 city_name: str = "北京",
                 num_pages: int = 50):
    """
    主函数：并发抓取多个页面
    """
    print(f"开始抓取【{city_name}】(cityId={city_id}) 前 {num_pages} 页酒店（每页20家）...")

    def worker(page):
        time.sleep(random.uniform(0.4, 1.5))  # 随机延迟防风控
        return fetch_one_page(page, city_id)

    all_hotels.clear()
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(worker, p): p for p in range(1, num_pages + 1)}

        for future in tqdm(concurrent.futures.as_completed(futures),
                           total=num_pages, desc="抓取进度", unit="页"):
            page_result = future.result()
            all_hotels.update(page_result)

    # 保存结果
    result = {
        "cityId": city_id,
        "cityName": city_name,
        "fetchTime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "totalHotels": len(all_hotels),
        "hotels": all_hotels
    }

    os.makedirs(output_dir, exist_ok=True)
    save_path = os.path.join(output_dir, f"{city_name}_hotels.json")
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"抓取完成！共获取 {len(all_hotels)} 家酒店")
    print(f"数据已保存 → {save_path}")
    return result

# Remove the if __name__ == "__main__" block as this is now a module
