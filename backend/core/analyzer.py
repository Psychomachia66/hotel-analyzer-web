
import json
import os
import random
from datetime import datetime, timedelta
from collections import defaultdict
from collections import Counter
import re

import jieba
import jieba.analyse
from snownlp import SnowNLP
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

from wordcloud import WordCloud
import numpy as np
import base64
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor, as_completed

import gensim
from gensim import corpora, models
import uuid

import openai
from openai import OpenAI

# ====================== 配置区 ======================

# 停用词（精简高频无意义词）
STOP_WORDS = {
    '的', '了', '在', '是', '有', '就', '不', '很', '和', '与', '及', '或',
    '这', '那', '个', '一', '上', '也', '到', '说', '要', '去', '你', '我',
    '他', '她', '它', '们', '啊', '哦', '嗯', '吧', '呢', '吗', '得', '之',
    '为', '对', '但', '而', '等', '与', '于', '中', '里', '对', '被', '从',
    '我们', '你们', '他们', '她们', '这里', '那里', '这个', '那个', '这样',
    '酒店', '房间', '入住', '感觉', '真的', '非常', '特别', '还是', '还是',
}

# 分类关键词（大幅扩展，高召回版）
CATEGORIES = {
    'environment': [
        '环境', '周边', '风景', '空气', '江景', '湖景', '海景', '山景', '夜景', '景色',
        '绿化', '花园', '庭院', '小区', '景点', '景区', '周围', '安静', '吵闹', '噪音',
        '街道', '马路', '窗外', '视野', '景观', '绿化', '卫生', '干净', '脏'
    ],
    'traffic': [
        '交通', '位置', '地段', '方便', '地铁', '公交', '机场', '高铁', '车站',
        '打车', '停车', '停车场', '离', '近', '远', '步行', '分钟', '公里', '中心',
        '市区', '商圈', '周边', '出行', '便利'
    ],
    'facilities': [
        '设施', '设备', '装修', '硬件', '空调', '热水', '热水器', '马桶', '淋浴',
        '卫生间', '洗手间', '浴室', '浴缸', '阳台', '窗户', '窗', '隔音', '隔音效果',
        '电视', '冰箱', '床', '被子', '枕头', '沙发', '桌子', '椅子', '灯光', '照明',
        '电梯', '走廊', '大堂', '大厅', '智能', '新旧', '老旧', '翻新'
    ],
    'service': [
        '服务', '态度', '前台', '接待', '服务员', '工作人员', '老板', '店家', '房东',
        '热情', '耐心', '专业', '周到', '贴心', '微笑', '效率', '速度', '响应',
        '帮忙', '帮助', '升级', '送', '接送', '接机', '小姐姐', '小哥', '管家'
    ],
    'meals': [
        '早餐', '早饭', '餐饮', '餐厅', '饭', '菜', '味道', '好吃', '难吃', '丰富',
        '品种', '水果', '咖啡', '茶', '点心', '包子', '粥', '牛奶', '鸡蛋', '自助',
        '美食', '小吃', '宵夜', '烧烤', '食材', '新鲜', '卫生', '餐厅环境'
    ]
}

# 情感阈值（酒店领域实测最优）
POSITIVE_THRESHOLD = 0.70
NEGATIVE_THRESHOLD = 0.30

# ====================== 工具函数 ======================

def find_chinese_font():
    """自动寻找系统中文字体，优先简体中文字体"""
    candidates = [
        'C:/Windows/Fonts/simhei.ttf',  # SimHei for Simplified Chinese
        'simhei.ttf'
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    print("警告: 未找到中文字体，词云可能无法显示中文")
    return None

FONT_PATH = find_chinese_font()

# ====================== 核心分析函数 ======================

def analyze_sentiment(comments, category=None):
    sentiments = []
    positive_comments = []
    negative_comments = []
    neutral_comments = []
    scores = []

    def process_comment(comment):
        text = comment.get('content', '').strip()
        if not text or len(text) < 5:
            return None, None, None

        # 分类匹配（允许重叠）
        if category:
            keywords = CATEGORIES.get(category, [])
            if not any(kw in text for kw in keywords):
                return None, None, None

        s = SnowNLP(text)
        score = s.sentiments

        if score >= POSITIVE_THRESHOLD:
            return 'positive', text, score
        elif score <= NEGATIVE_THRESHOLD:
            return 'negative', text, score
        else:
            return 'neutral', text, score

    with ThreadPoolExecutor() as executor:
        futures = [executor.submit(process_comment, comment) for comment in comments]
        for future in as_completed(futures):
            sentiment, text, score = future.result()
            if sentiment:
                sentiments.append(sentiment)
                scores.append(score)
                if sentiment == 'positive':
                    positive_comments.append(text)
                elif sentiment == 'negative':
                    negative_comments.append(text)
                else:
                    neutral_comments.append(text)

    return sentiments, positive_comments, negative_comments, neutral_comments, scores


def extract_keywords(texts, topK=30):
    """使用 TextRank 提取关键词"""
    if not texts:
        return []
    full_text = '。 '.join(texts)
    keywords = jieba.analyse.textrank(full_text, topK=topK, withWeight=True,
                                     allowPOS=('n', 'nr', 'ns', 'nt', 'nz', 'v', 'a'))
    return keywords


def generate_wordcloud_file(texts, output_file, title, keywords=None):
    """生成词云并保存到文件（用于命令行版本）"""
    if not texts:
        print(f"跳过词云生成（无数据）: {title}")
        return
    word_list = []
    for text in texts:
        words = jieba.lcut(text)
        word_list.extend([w for w in words if w not in STOP_WORDS and len(w) > 1])

    text_str = ' '.join(word_list)
    if not text_str.strip():
        print(f"跳过词云生成（无有效词）: {title}")
        return

    wc = WordCloud(
        font_path=FONT_PATH,
        width=1000, height=600,
        background_color='white',
        max_words=100,
        collocations=False,
        random_state=42
    ).generate(text_str)

    plt.figure(figsize=(12, 7))
    plt.imshow(wc, interpolation='bilinear')
    plt.axis('off')
    plt.title(title, fontsize=18, pad=20)
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"词云已保存: {output_file}")


def plot_pie_chart(sentiments, output_file, title):
    counts = Counter(sentiments)
    sizes = [counts.get('positive', 0), counts.get('neutral', 0), counts.get('negative', 0)]
    labels = ['好评', '中评', '差评']
    colors = ['#ff6b6b', '#4ecdc4', '#45b7d1']

    if sum(sizes) == 0:
        return

    plt.figure(figsize=(8, 6))
    plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
            startangle=90, textprops={'fontsize': 12})
    plt.title(title, fontsize=16, pad=20)
    plt.axis('equal')
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"饼图已保存: {output_file}")


def print_report(category, total, pos_rate, avg_score, keywords):
    print(f"{category:<18} | 样本数: {total:4} | 好评率: {pos_rate:5.1f}% | 平均情感分: {avg_score:.3f}")
    if keywords:
        top5 = " | ".join([f"{k}({w:.2f})" for k, w in keywords[:5]])
        print(f"   高频关键词 → {top5}\n")


# ====================== 从 app.py 迁移的分析函数 ======================

# 预处理函数（直接复制自 app.py 并优化）
def preprocess_comments(comments):
    data = []
    pos_count = neg_count = 0

    for c in comments:
        text = str(c.get("content") or "")
        rating = int(c.get("rating") or 3)
        date_str = c.get("createDate", "")

        try:
            date = datetime.strptime(date_str.split(" ")[0], "%Y-%m-%d")
        except:
            date = datetime.now() - timedelta(days=random.randint(0, 30))

        if rating >= 5:
            sentiment = "positive"
            pos_count += 1
        elif rating <= 3:
            sentiment = "negative"
            neg_count += 1
        else:
            sentiment = "neutral"

        words = [w for w in jieba.cut(text) if len(w) > 1 and w not in STOP_WORDS and re.match(r'[\u4e00-\u9fff]', w)]
        data.append({"text": text, "words": words, "sentiment": sentiment, "date": date, "rating": rating})

    return data, pos_count, neg_count

# 情感趋势数据
def get_sentiment_trend_data(processed):
    if not processed:
        return [], []
    
    dates = [c["date"] for c in processed]
    min_date = min(dates)
    max_date = max(dates)
    span_days = (max_date - min_date).days + 1  # include both ends
    
    if span_days <= 1:
        return [], []
    
    if span_days < 30:
        interval = 1
    elif span_days < 90:
        interval = 3
    elif span_days < 365:
        interval = 7
    else:
        interval = 30
    
    groups = defaultdict(list)
    for c in processed:
        delta = (c["date"] - min_date).days
        group_offset = (delta // interval) * interval
        group_key = min_date + timedelta(days=group_offset)
        val = 1 if c["sentiment"] == "positive" else -1 if c["sentiment"] == "negative" else 0
        groups[group_key].append(val)
    
    group_dates = sorted(groups.keys())
    values = [np.mean(groups[d]) for d in group_dates]
    return group_dates, values

# 高频词数据
def get_top_words_data(processed, sentiment, top_n=20):
    words = [w for c in processed if c["sentiment"] == sentiment for w in c["words"]]
    top = Counter(words).most_common(top_n)
    return top

# 词云生成（返回 WordCloud 对象或图像数据）
def generate_wordcloud(texts, positive=True):
    if not texts:
        return ''
    
    # 分词处理
    word_list = []
    for text in texts:
        words = jieba.lcut(str(text))
        word_list.extend([w for w in words if w not in STOP_WORDS and len(w) > 1])
    
    if not word_list:
        return ''
    
    text_str = ' '.join(word_list)

    wc = WordCloud(
        width=1000, height=700,
        background_color="white" if positive else "#1a1a1a",
        font_path=FONT_PATH,
        max_words=100,
        colormap="Greens" if positive else "Reds_r",
        random_state=42
    ).generate(text_str)

    buffered = BytesIO()
    wc.to_image().save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return f"data:image/png;base64,{img_str}"

# 特定关键词趋势
def get_keyword_trend_data(processed, keywords):
    keywords_list = keywords.split()
    filtered = [c for c in processed if any(k in " ".join(c["words"]) for k in keywords_list)]

    if len(filtered) < 3:
        return [], []
    
    dates = [c["date"] for c in filtered]
    min_date = min(dates)
    max_date = max(dates)
    span_days = (max_date - min_date).days + 1
    
    if span_days <= 1:
        return [], []
    
    if span_days < 30:
        interval = 1
    elif span_days < 90:
        interval = 3
    elif span_days < 365:
        interval = 7
    else:
        interval = 30
    
    groups = defaultdict(list)
    for c in filtered:
        delta = (c["date"] - min_date).days
        group_offset = (delta // interval) * interval
        group_key = min_date + timedelta(days=group_offset)
        val = 1 if c["sentiment"] == "positive" else -1
        groups[group_key].append(val)
    
    group_dates = sorted(groups.keys())
    values = [np.mean(groups[d]) for d in group_dates]
    return group_dates, values

# 整合到主分析函数中（扩展原有函数）
def analyze_hotel_comments(comments):
    results = {'overall': {}, 'categories': {}}
    
    # 使用新预处理
    processed, pos_count, neg_count = preprocess_comments(comments)
    neutral_count = len(processed) - pos_count - neg_count
    results['processed'] = processed
    results['pos_count'] = pos_count
    results['neg_count'] = neg_count
    
    # 原有整体分析（合并）
    sentiments, pos_texts, neg_texts, neu_texts, scores = analyze_sentiment(comments)  # 保留原有，如果需要
    
    pos_rate = sentiments.count('positive') / len(sentiments) * 100 if sentiments else 0
    avg_score = sum(scores) / len(scores) if scores else 0
    keywords = extract_keywords(pos_texts + neg_texts, topK=20)
    
    results['overall'] = {
        'sentiments': sentiments,
        'pos_rate': pos_rate,
        'avg_score': avg_score,
        'keywords': keywords,
        'pos_texts': pos_texts,
        'neg_texts': neg_texts,
        'top_positive_words': get_top_words_data(processed, 'positive'),
        'top_negative_words': get_top_words_data(processed, 'negative'),
        'trend_dates': [d.strftime("%Y-%m-%d") for d in get_sentiment_trend_data(processed)[0]],
        'trend_values': get_sentiment_trend_data(processed)[1],
        'pos_count': pos_count,
        'neg_count': neg_count,
        'neutral_count': neutral_count,
    }
    
    # 新增：完整评论列表
    results['overall']['all_comments'] = [
        {
            'id': str(uuid.uuid4()),
            'content': c.get('content', ''),
            'rating': c.get('rating', 0),
            'createDate': c.get('createDate', '')
        } for c in comments if c.get('content')
    ]
    
    # 新增：主题建模 (LDA)
    texts = [[w for w in jieba.lcut(c['content']) if w not in STOP_WORDS and len(w) > 1] for c in comments if c.get('content')]
    if texts:
        dictionary = corpora.Dictionary(texts)
        corpus = [dictionary.doc2bow(text) for text in texts]
        lda = models.LdaModel(corpus, num_topics=5, id2word=dictionary, passes=15, random_state=42)
        results['overall']['topics'] = [
            {
                'topic_id': i,
                'top_words': [word for word, _ in lda.show_topic(i, topn=10)]
            } for i in range(5)
        ]
    else:
        results['overall']['topics'] = []

    # For overall frequencies
    def segment_text(text):
        return [w for w in jieba.lcut(text) if w not in STOP_WORDS and len(w) > 1]

    with ThreadPoolExecutor() as executor:
        pos_words = list(executor.map(segment_text, pos_texts))
        neg_words = list(executor.map(segment_text, neg_texts))
    pos_freq = Counter(w for sublist in pos_words for w in sublist)
    neg_freq = Counter(w for sublist in neg_words for w in sublist)
    
    results['overall']['positive_frequencies'] = dict(pos_freq)
    results['overall']['negative_frequencies'] = dict(neg_freq)
    
    # 类别分析（原有）
    for cat_cn, cat_en in [
        ('环境卫生', 'environment'),
        ('交通位置', 'traffic'),
        ('设施设备', 'facilities'),
        ('服务态度', 'service'),
        ('餐饮早餐', 'meals')
    ]:
        sents, pos, neg, neu, scores_cat = analyze_sentiment(comments, category=cat_en)
        if not scores_cat:
            continue
        
        pos_rate_cat = sents.count('positive') / len(sents) * 100
        avg_cat = sum(scores_cat) / len(scores_cat)
        cat_keywords = extract_keywords(pos + neg, topK=15)
        neutral_cat = len(sents) - sents.count('positive') - sents.count('negative')
        
        results['categories'][cat_cn] = {
            'sentiments': sents,
            'pos_rate': pos_rate_cat,
            'avg_score': avg_cat,
            'keywords': cat_keywords,
            'pos_texts': pos,
            'neg_texts': neg,
            'pos_count': sents.count('positive'),
            'neg_count': sents.count('negative'),
            'neutral_count': neutral_cat,
        }
        
        # For category frequencies
        with ThreadPoolExecutor() as executor:
            cat_pos_words = list(executor.map(segment_text, pos))
            cat_neg_words = list(executor.map(segment_text, neg))
        cat_pos_freq = Counter(w for sublist in cat_pos_words for w in sublist)
        cat_neg_freq = Counter(w for sublist in cat_neg_words for w in sublist)
        
        results['categories'][cat_cn]['positive_frequencies'] = dict(cat_pos_freq)
        results['categories'][cat_cn]['negative_frequencies'] = dict(cat_neg_freq)
    
    # 新增：OpenAI 总结
    client = OpenAI(
        api_key='sk-a910c48e5b0041c5a3d055bc2474a302',
        base_url='https://api.deepseek.com/v1'
    )
    
    # 采样正/负评论 (前10条)
    pos_sample = ' '.join(pos_texts[:10])
    neg_sample = ' '.join(neg_texts[:10])
    
    # 正评总结
    if pos_sample:
        pos_response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": f"总结这些酒店好评的关键点，并给出积极反馈: {pos_sample}"}]
        )
        results['overall']['positive_summary'] = pos_response.choices[0].message.content
    else:
        results['overall']['positive_summary'] = "无足够好评数据生成总结。"
    
    # 负评总结 + 推荐
    if neg_sample:
        neg_response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": f"总结这些酒店差评的关键问题，并给出改进推荐: {neg_sample}"}]
        )
        results['overall']['negative_summary'] = neg_response.choices[0].message.content
    else:
        results['overall']['negative_summary'] = "无足够差评数据生成总结。"
    
    return results
