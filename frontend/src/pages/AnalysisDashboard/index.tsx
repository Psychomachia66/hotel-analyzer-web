import { PageContainer } from '@ant-design/pro-components';
import { Card, Col, Row, Select, message, Spin, Statistic, Tooltip, Input, Table, Button, Typography } from 'antd';
import { request } from '@umijs/max';
import { useEffect, useState, useCallback, useRef } from 'react';
import { Pie } from '@ant-design/charts';
import ReactECharts from 'echarts-for-react';
import WordCloudCard from '../components/WordCloudCard'; // If needed
import { useModel } from '@umijs/max';
import { Tabs } from 'antd';
import ReactWordcloud from 'react-wordcloud';
import { Popover, List, Tag } from 'antd';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

// Add interface for analysis data
interface AnalysisData {
  overall: {
    pos_count: number;
    neg_count: number;
    neutral_count: number;
    pos_rate: number;
    avg_score: number;
    keywords: [string, number][];
    top_positive_words: [string, number][];
    top_negative_words: [string, number][];
    trend_dates: string[];
    trend_values: number[];
    wordcloud_positive: string;
    wordcloud_negative: string;
    positive_frequencies: Record<string, number>;
    negative_frequencies: Record<string, number>;
    pos_texts: string[];
    neg_texts: string[];
    all_comments: { id: string; content: string; rating: number; createDate: string }[];  // 新增
    topics: { topic_id: number; top_words: string[] }[];  // 新增
    positive_summary: string;
    negative_summary: string;
  };
  categories: Record<string, {
    pos_count: number;
    neg_count: number;
    neutral_count: number;
    pos_rate: number;
    avg_score: number;
    keywords: [string, number][];
    wordcloud_positive: string;
    wordcloud_negative: string;
    positive_frequencies: Record<string, number>;
    negative_frequencies: Record<string, number>;
    pos_texts: string[];
    neg_texts: string[];
  }>;
  hotelId?: string; // Add this
}

// Add Hotel interface
interface Hotel {
  hotelId: string;
  hotelName: string;
}

const pieConfig = (pos: number, neg: number, neutral: number) => ({
  data: [
    { type: '好评', value: pos, color: '#52c41a' },
    { type: '差评', value: neg, color: '#f5222d' },
    { type: '中性', value: neutral, color: '#d9d9d9' },
  ],
  angleField: 'value',
  colorField: 'type',
  color: ({ type }: { type: string }) => ({ '好评': '#52c41a', '差评': '#f5222d', '中性': '#d9d9d9' }[type]),
  radius: 1,
  innerRadius: 0.6,
  label: { type: 'inner', offset: '-50%', content: '{value}', style: { textAlign: 'center', fontSize: 14 } },
  statistic: {
    title: false,
    content: { style: { whiteSpace: 'pre-wrap', overflow: 'hidden', textOverflow: 'ellipsis' } },
  },
  legend: { layout: 'horizontal', position: 'bottom' },
  interactions: [{ type: 'element-selected' }, { type: 'element-active' }],
  animation: false,
});

const trendOption = (dates: string[], values: number[]) => ({
  xAxis: { type: 'category', data: dates },
  yAxis: { type: 'value' },
  series: [{ data: values, type: 'line' }],
});

const InteractiveWordcloud = ({ frequencies, texts, sentiment }: { frequencies: Record<string, number>; texts: string[]; sentiment: string }) => {
  const [hoveredWord, setHoveredWord] = useState<string | null>(null);
  const [popoverVisible, setPopoverVisible] = useState(false);

  const handleMouseOver = (word: { text: string }) => {
    setHoveredWord(word.text);
    setPopoverVisible(true);
  };

  const relatedComments = hoveredWord ? texts.filter(text => text.includes(hoveredWord)).slice(0, 5) : [];

  return (
    <Popover
      content={<List
        size="small"
        header={`包含 "${hoveredWord}" 的评论`}
        dataSource={relatedComments}
        renderItem={item => <List.Item>{item.substring(0, 100)}...</List.Item>}
      />}
      title="相关评论"
      trigger="hover"
      open={popoverVisible}
      onOpenChange={setPopoverVisible}
    >
      <div style={{ width: '100%', height: '400px' }}>
        <ReactWordcloud
          words={Object.entries(frequencies).sort((a, b) => b[1] - a[1]).slice(0, 50).map<{ text: string; value: number }>(([text, value]) => ({ text, value }))}
          options={{
            rotations: 3,
            rotationAngles: [-90, 90], // Adjust to [min, max]
            fontSizes: [12, 60],
            padding: 2,
            colors: sentiment === 'positive' ? ['#52c41a', '#389e0d', '#95de64'] : ['#f5222d', '#cf1322', '#f56565'],
            enableTooltip: true,
            deterministic: true,
            transitionDuration: 0, // Disable animation to reduce lag
          }}
          callbacks={{ onWordMouseOver: handleMouseOver }}
        />
      </div>
    </Popover>
  );
};

const AnalysisDashboard: React.FC = () => {
  const { hotels, selectedHotelId, setSelectedHotelId } = useModel('global');
  const { analysis, setAnalysis } = useModel('global');
  const [loading, setLoading] = useState(false);
  const [filterKeyword, setFilterKeyword] = useState(''); // 新增：过滤关键词状态
  const [expandPositive, setExpandPositive] = useState(false);
  const [expandNegative, setExpandNegative] = useState(false);
  const { Paragraph } = Typography;
  
  // 使用 ref 来跟踪正在进行的请求，避免重复请求
  const fetchingRef = useRef<string | null>(null);

  // 分析函数：使用 useCallback 优化，避免不必要的重新创建
  const fetchAnalysis = useCallback(async (hotelId: string) => {
    if (!hotelId) return;
    
    // 如果已经在请求相同的酒店，则不重复请求
    if (fetchingRef.current === hotelId) {
      return;
    }
    
    fetchingRef.current = hotelId;
    setLoading(true);
    
    try {
      const res = await request(`/api/analysis/${hotelId}`);
      setAnalysis({ ...res, hotelId: hotelId });
    } catch (error) {
      console.error('Failed to fetch analysis:', error);
      message.error('分析失败，请确保评论数据已抓取');
    } finally {
      setLoading(false);
      fetchingRef.current = null;
    }
  }, [setAnalysis]);

  // 处理酒店选择变化 - 只更新选中状态，不清除分析结果
  const handleHotelChange = (hotelId: string) => {
    setSelectedHotelId(hotelId);
    // 如果切换了酒店，清除旧的分析结果
    if (analysis && analysis.hotelId !== hotelId) {
      setAnalysis(null);
    }
  };

  // 开始分析 - 参考 app.py 的逻辑，点击按钮后立即调用 API
  const handleStartAnalysis = async () => {
    if (!selectedHotelId) {
      message.warning('请先选择酒店');
      return;
    }

    // 清除旧的分析结果，立即显示加载状态
    setAnalysis(null);
    
    // 立即调用分析 API
    await fetchAnalysis(selectedHotelId);
  };

  // 新增：过滤评论函数
  const filteredComments = analysis?.overall?.all_comments?.filter((comment: { content: string; rating: number; createDate: string }) =>
    comment.content.toLowerCase().includes(filterKeyword.toLowerCase())
  ) || [];

  type CommentType = { id: string; content: string; rating: number; createDate: string };

  // 获取当前选中的酒店信息
  const selectedHotel = hotels.find((h: Hotel) => h.hotelId === selectedHotelId);

  return (
    <PageContainer header={{ title: '分析大屏' }}>
      {/* 选择酒店区域 */}
      <Card style={{ marginBottom: 24 }}>
        <div style={{ display: 'flex', gap: 16, alignItems: 'center', flexWrap: 'wrap' }}>
          <div style={{ flex: 1, minWidth: 300 }}>
            <div style={{ marginBottom: 8, fontWeight: 'bold' }}>选择酒店：</div>
            <Select
              value={selectedHotelId}
              onChange={handleHotelChange}
              options={hotels.map((h: Hotel) => ({ value: h.hotelId, label: h.hotelName }))}
              placeholder="请选择酒店"
              style={{ width: '100%' }}
              showSearch
              filterOption={(input, option) =>
                (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
              }
            />
          </div>
          {selectedHotel && (
            <div style={{ flex: 1, minWidth: 200 }}>
              <div style={{ marginBottom: 8, fontWeight: 'bold' }}>酒店信息：</div>
              <div style={{ color: '#666' }}>
                {selectedHotel.hotelName}
              </div>
            </div>
          )}
          <div>
            <Button 
              onClick={handleStartAnalysis} 
              loading={loading}
              type="primary"
              size="large"
              disabled={!selectedHotelId}
              style={{ 
                height: 56,
                fontSize: 16,
                fontWeight: 'bold',
                paddingLeft: 32,
                paddingRight: 32,
                backgroundColor: loading ? undefined : '#52c41a',
                borderColor: loading ? undefined : '#52c41a'
              }}
            >
              {loading ? '分析中...' : '开始分析'}
            </Button>
          </div>
        </div>
      </Card>

      {/* 分析结果区域 */}
      {loading ? (
        <Card>
          <div style={{ textAlign: 'center', padding: '80px 0' }}>
            <Spin size="large" />
            <div style={{ marginTop: 16, fontSize: 16, color: '#666' }}>
              正在分析中，请稍候...
            </div>
          </div>
        </Card>
      ) : analysis?.overall ? (
        <Tabs defaultActiveKey="overall" items={[
          {
            label: '整体',
            key: 'overall',
            children: (
              <>
                <Row gutter={24} style={{ marginBottom: 24 }}>
                  <Col xs={24} sm={12} md={8}>
                    <Statistic title="好评率" value={analysis.overall.pos_rate} precision={2} suffix="%" valueStyle={{ color: '#52c41a' }} />
                  </Col>
                  <Col xs={24} sm={12} md={8}>
                    <Statistic title="平均分数" value={analysis.overall.avg_score} precision={2} valueStyle={{ color: '#1890ff' }} />
                  </Col>
                </Row>

                <Row gutter={24} style={{ marginBottom: 24 }}>
                  <Col xs={24} md={8}>
                    <Card title="情感分布">
                      <Pie {...pieConfig(analysis.overall.pos_count, analysis.overall.neg_count, analysis.overall.neutral_count)} />
                    </Card>
                  </Col>
                  <Col xs={24} md={8}>
                    <Card title="好评词云">
                      <InteractiveWordcloud frequencies={analysis.overall.positive_frequencies} texts={analysis.overall.pos_texts} sentiment="positive" />
                    </Card>
                  </Col>
                  <Col xs={24} md={8}>
                    <Card title="差评词云">
                      <InteractiveWordcloud frequencies={analysis.overall.negative_frequencies} texts={analysis.overall.neg_texts} sentiment="negative" />
                    </Card>
                  </Col>
                </Row>

                <Card title="情感趋势" style={{ marginBottom: 24 }}>
                  <ReactECharts option={trendOption(analysis.overall.trend_dates, analysis.overall.trend_values)} style={{ height: '400px', width: '100%' }} />
                </Card>

                <Row gutter={24} style={{ marginBottom: 24 }}>
                  <Col xs={24} md={12}>
                    <Card title="高频好评词">
                      {(expandPositive ? analysis.overall.top_positive_words : analysis.overall.top_positive_words.slice(0, 5)).map(([word, count]: [string, number]) => (
                        <div key={word}>{word}: {count}</div>
                      ))}
                      <Button type="link" onClick={() => setExpandPositive(!expandPositive)}>
                        {expandPositive ? '收起' : '展开全部'}
                      </Button>
                    </Card>
                  </Col>
                  <Col xs={24} md={12}>
                    <Card title="高频差评词">
                      {(expandNegative ? analysis.overall.top_negative_words : analysis.overall.top_negative_words.slice(0, 5)).map(([word, count]: [string, number]) => (
                        <div key={word}>{word}: {count}</div>
                      ))}
                      <Button type="link" onClick={() => setExpandNegative(!expandNegative)}>
                        {expandNegative ? '收起' : '展开全部'}
                      </Button>
                    </Card>
                  </Col>
                </Row>

                <Card title="评论列表" style={{ marginBottom: 24 }}>
                  <Input.Search
                    placeholder="输入关键词过滤评论"
                    onSearch={value => setFilterKeyword(value)}
                    style={{ marginBottom: 16 }}
                  />
                  <Table
                    dataSource={filteredComments}
                    columns={[
                      { title: '评论内容', dataIndex: 'content', key: 'content', sorter: (a: CommentType, b: CommentType) => a.content.localeCompare(b.content) },
                      { title: '评分', dataIndex: 'rating', key: 'rating', sorter: (a: CommentType, b: CommentType) => a.rating - b.rating },
                      { title: '日期', dataIndex: 'createDate', key: 'createDate', sorter: (a: CommentType, b: CommentType) => new Date(a.createDate).getTime() - new Date(b.createDate).getTime() },
                    ]}
                    pagination={{ pageSize: 10 }}  // 分页以防太多
                    rowKey="id"  // 唯一键
                  />
                </Card>

                <Card title="评论主题聚类">
                  <List
                    dataSource={analysis.overall.topics}
                    renderItem={(topic: { topic_id: number; top_words: string[] }) => (
                      <List.Item>
                        <strong>主题 {topic.topic_id + 1}:</strong>
                        <div style={{ marginLeft: 8 }}>
                          {topic.top_words.map(word => <Tag color="blue" key={word}>{word}</Tag>)}
                        </div>
                      </List.Item>
                    )}
                  />
                </Card>
              </>
            ),
          },
          // 新增：AI 总结 Tab
          {
            label: 'AI 总结',
            key: 'ai',
            children: (
              <Card title="AI 酒店评价总结">
                <Paragraph strong>好评总结（推荐点）：</Paragraph>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{analysis.overall.positive_summary}</ReactMarkdown>
                <Paragraph strong>差评总结（潜在问题及建议）：</Paragraph>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{analysis.overall.negative_summary}</ReactMarkdown>
              </Card>
            ),
          },
          ...Object.keys(analysis.categories).filter(cat => cat !== '性价比').map(category => ({
            label: category,
            key: category,
            children: (
              <Row gutter={24}>
                <Col xs={24} md={12}>
                  <Card title={`${category} 情感分布`} style={{ minHeight: '400px' }}>
                    <Tooltip title={`${category} 情感分布`}>
                      <Pie {...pieConfig(analysis.categories[category].pos_count, analysis.categories[category].neg_count, analysis.categories[category].neutral_count)} />
                    </Tooltip>
                  </Card>
                </Col>
                <Col xs={24} sm={12} md={6}>
                  <Card title={`${category} 好评词云`} style={{ minHeight: '400px' }}>
                    <Tooltip title={`${category} 好评词云`}>
                      <InteractiveWordcloud frequencies={analysis.categories[category].positive_frequencies} texts={analysis.categories[category].pos_texts} sentiment="positive" />
                    </Tooltip>
                  </Card>
                </Col>
                <Col xs={24} sm={12} md={6}>
                  <Card title={`${category} 差评词云`} style={{ minHeight: '400px' }}>
                    <Tooltip title={`${category} 差评词云`}>
                      <InteractiveWordcloud frequencies={analysis.categories[category].negative_frequencies} texts={analysis.categories[category].neg_texts} sentiment="negative" />
                    </Tooltip>
                  </Card>
                </Col>
              </Row>
            ),
          })),
        ]} />
      ) : (
        <Card>
          <div style={{ textAlign: 'center', padding: '80px 0' }}>
            <div style={{ fontSize: 18, color: '#999', marginBottom: 16 }}>
              {selectedHotelId 
                ? '请点击"开始分析"按钮开始分析酒店评论'
                : '请先选择酒店，然后点击"开始分析"按钮'}
            </div>
            {selectedHotelId && (
              <Button 
                onClick={handleStartAnalysis}
                type="primary"
                size="large"
                style={{ 
                  fontSize: 16,
                  fontWeight: 'bold',
                  paddingLeft: 32,
                  paddingRight: 32,
                  backgroundColor: '#52c41a',
                  borderColor: '#52c41a'
                }}
              >
                开始分析
              </Button>
            )}
          </div>
        </Card>
      )}
    </PageContainer>
  );
};

export default AnalysisDashboard;
