// 全局共享数据示例
import { DEFAULT_NAME } from '@/constants';
import { useState } from 'react';
import type { AnalysisData } from '../pages/AnalysisDashboard';

export default () => {
  const [name, setName] = useState('');
  const [hotels, setHotels] = useState([]);
  const [currentCity, setCurrentCity] = useState('');
  const [selectedHotelId, setSelectedHotelId] = useState<string | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [analysis, setAnalysis] = useState<AnalysisData | null>(null);

  return {
    name,
    setName,
    hotels,
    setHotels,
    currentCity,
    setCurrentCity,
    selectedHotelId,
    setSelectedHotelId,
    comments,
    setComments,
    analysis,
    setAnalysis,
  };
};
