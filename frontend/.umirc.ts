import { defineConfig } from '@umijs/max';

export default defineConfig({
  antd: {},
  access: {},
  model: {},
  initialState: {},
  request: {},
  layout: {
    title: '携程酒店评论在线获取分析系统',
  },
  proxy: {
    '/api/': {
      target: 'http://localhost:8001/',
      changeOrigin: true,
      pathRewrite: { '^/api': '' },
    },
  },
  routes: [
    {
      path: '/',
      redirect: '/home',
    },
    {
      name: '首页',
      path: '/home',
      component: './Home',
    },
    {
      name: '酒店列表',
      path: '/hotel-list',
      component: './HotelList',
      keepalive: true,
    },
    {
      name: '抓取评论',
      path: '/comment-fetch',
      component: './CommentFetch',
      keepalive: true,
    },
    {
      name: '分析大屏',
      path: '/analysis-dashboard',
      component: './AnalysisDashboard',
      keepalive: true,
    },
  ],
  npmClient: 'npm',
});

