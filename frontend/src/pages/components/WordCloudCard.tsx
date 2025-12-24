import React from 'react';
import WordCloud from 'react-wordcloud';

interface WordCloudCardProps {
  data: { text: string; value: number }[];
}

const WordCloudCard: React.FC<WordCloudCardProps> = ({ data }) => {
  return <WordCloud words={data} />;
};

export default WordCloudCard;
