import { PageContainer } from '@ant-design/pro-components';
import { Button, Form, Input } from 'antd';
import { request, history } from '@umijs/max';
import { message } from 'antd';
import { useModel } from '@umijs/max';
import { Select } from 'antd';
import { Carousel, Image, Card, Col, Row, List, Space } from 'antd';
import { ProTable } from '@ant-design/pro-table';
import { useState } from 'react';

interface Hotel {
  hotelId: string;
  hotelName: string;
  images: string[];
  // Add other fields as needed
}

interface Comment {
  content: string;
  rating: number;
  createDate: string;
  // Add other fields
}

const CommentFetch: React.FC = () => {
  const { hotels, selectedHotelId, setSelectedHotelId, comments, setComments } = useModel('global');
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();

  const onFinish = async (values: { hotelId: string; maxPages: number }) => {
    setLoading(true);
    try {
      await request(`/api/comments/fetch/${values.hotelId}`, {
        method: 'POST',
        data: { max_pages: values.maxPages },
      });
      message.success('评论抓取成功！');
      setSelectedHotelId(values.hotelId);
      // Fetch comments for display
      const res = await request(`/api/comments/list/${values.hotelId}`);
      setComments(res);
    } catch (error) {
      message.error('评论抓取失败');
    } finally {
      setLoading(false);
    }
  };

  // 跳转到分析页面
  const handleGoToAnalysis = () => {
    if (!selectedHotelId) {
      message.warning('请先选择并抓取酒店评论');
      return;
    }
    history.push('/analysis-dashboard');
  };

  const selectedHotel = hotels.find(h => h.hotelId === selectedHotelId) || { images: [] as string[] };

  return (
    <PageContainer
      header={{
        title: '抓取评论',
      }}
    >
      <Form form={form} onFinish={onFinish}>
        <Form.Item name="hotelId" label="选择酒店" rules={[{ required: true }]}>
          <Select options={hotels.map(h => ({ value: h.hotelId, label: h.hotelName }))} />
        </Form.Item>
        <Form.Item name="maxPages" label="页数" rules={[{ required: true }]}>
          <Input type="number" />
        </Form.Item>
        <Space>
          <Button type="primary" htmlType="submit" loading={loading}>开始抓取</Button>
          {comments.length > 0 && selectedHotelId && (
            <Button 
              type="default" 
              onClick={handleGoToAnalysis}
              style={{ backgroundColor: '#52c41a', color: 'white', borderColor: '#52c41a' }}
            >
              前往分析页面
            </Button>
          )}
        </Space>
      </Form>
      {selectedHotel && comments.length > 0 && (
        <Row gutter={16} style={{ marginTop: 20 }}>
          <Col span={12}>
            <Card title="酒店图片" style={{ height: '700px' }}>
              <Carousel autoplay style={{ height: '100%' }}>
                {selectedHotel.images.map((img: string, index: number) => (
                  <div key={index}>
                    <Image src={img} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                  </div>
                ))}
              </Carousel>
            </Card>
          </Col>
          <Col span={12}>
            <Card title="评论列表" style={{ height: '700px', overflowY: 'auto' }}>
              <List
                dataSource={comments}
                renderItem={(item: Comment) => (
                  <List.Item>
                    <div>
                      <p>{item.content}</p>
                      <p>评分: {item.rating} | 日期: {item.createDate}</p>
                    </div>
                  </List.Item>
                )}
              />
            </Card>
          </Col>
        </Row>
      )}
    </PageContainer>
  );
};

export default CommentFetch;
