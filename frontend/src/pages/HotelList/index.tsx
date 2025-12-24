import { PageContainer } from '@ant-design/pro-components';
import { ProTable } from '@ant-design/pro-table';
import { request } from '@umijs/max';
import { useEffect, useState } from 'react';
import { useModel } from '@umijs/max';
import { Button, Form, Input, Select, message } from 'antd';

// Define city config (id: name)
const CITY_CONFIG: Record<number, string> = {
  1: '北京',
  2: '上海',
  32: '广州',
  30: '深圳',
  28: '成都',
  17: '杭州',
  // Add more as needed
};

const HotelList: React.FC = () => {
  const { hotels, setHotels, setCurrentCity } = useModel('global');
  const [form] = Form.useForm();

  // Ensure hotels is array
  const hotelData = Array.isArray(hotels) ? hotels : [];

  const onFinish = async (values: { cityId: number; numPages: number }) => {
    try {
      await request('/api/hotels/fetch', {
        method: 'POST',
        data: {
          city_id: Number(values.cityId),
          city_name: CITY_CONFIG[values.cityId],
          num_pages: Number(values.numPages)
        },
      });
      const res = await request(`/api/hotels/list/${CITY_CONFIG[values.cityId]}`);
      setHotels(res);
      setCurrentCity(CITY_CONFIG[values.cityId]);
      message.success('Hotels fetched successfully');
    } catch (error) {
      message.error('Failed to fetch hotels');
    }
  };

  return (
    <PageContainer header={{ title: '酒店列表' }}>
      <Form form={form} onFinish={onFinish} layout="inline">
        <Form.Item name="cityId" label="城市" rules={[{ required: true }]} style={{ width: '200px' }}>
          <Select options={Object.entries(CITY_CONFIG).map(([id, name]) => ({ value: Number(id), label: name }))} />
        </Form.Item>
        <Form.Item name="numPages" label="页数" rules={[{ required: true }]}>
          <Input type="number" />
        </Form.Item>
        <Button type="primary" htmlType="submit">查询酒店</Button>
      </Form>
      <ProTable
        search={false}  // Hide default search bar
        columns={[
          { title: '酒店名称', dataIndex: 'hotelName' },
          { title: '位置', dataIndex: 'positionDesc' },
          { title: '评分', dataIndex: 'score' },
          { title: '评论数', dataIndex: 'commentCount' },
        ]}
        dataSource={hotelData}
        rowKey="hotelId"
      />
    </PageContainer>
  );
};

export default HotelList;
