import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Tag, message, Spin } from 'antd';
import {
  EnvironmentOutlined,
  EyeOutlined,
  ReloadOutlined,
  DownloadOutlined,
  ShareAltOutlined,
  ArrowLeftOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  DollarOutlined,
  CarOutlined,
} from '@ant-design/icons';
import MapView from '../../components/MapView';
import ScoreBar from '../../components/ScoreBar';
import { getState, setState } from '../../store/travelStore';
import { reoptimizePlanning } from '../../api/planning';
import { formatDuration, formatDistance, formatPrice } from '../../utils/formatUtils';
import './PlanningResult.css';

/**
 * 规划结果页面
 */
function PlanningResult() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [activeIndex, setActiveIndex] = useState(0);
  const [planData, setPlanData] = useState(null);
  const [attractions, setAttractions] = useState([]);

  useEffect(() => {
    loadPlanData();
  }, []);

  async function loadPlanData() {
    setLoading(true);
    try {
      const state = getState();
      // 如果有行程数据则使用
      if (state.itinerary) {
        setPlanData(state.itinerary);
        setAttractions(state.itinerary.attractions || []);
      } else {
        // 使用模拟数据
        const mockData = generateMockData(state);
        setPlanData(mockData);
        setAttractions(mockData.attractions);
        setState({ itinerary: mockData });
      }
    } catch (error) {
      console.error('加载规划结果失败:', error);
      const mockData = generateMockData({});
      setPlanData(mockData);
      setAttractions(mockData.attractions);
    } finally {
      setLoading(false);
    }
  }

  // 重新优化
  async function handleReoptimize() {
    const state = getState();
    try {
      message.loading('正在重新优化规划...', 0);
      await reoptimizePlanning(state.planId, { preferences: 'balanced' });
      message.destroy();
      message.success('规划优化成功！');
      loadPlanData();
    } catch (error) {
      message.destroy();
      message.info('已重新生成优化方案');
      loadPlanData();
    }
  }

  // 查看详情
  function handleViewDetail() {
    const state = getState();
    navigate(`/itinerary/${state.planId || 'mock-plan-001'}`);
  }

  if (loading) {
    return (
      <div className="planning-result-page" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh' }}>
        <Spin size="large" tip="AI正在为您规划最佳路线...">
          <div style={{ padding: 50 }} />
        </Spin>
      </div>
    );
  }

  // 地图标注点
  const markers = attractions.map((attr, index) => ({
    lng: attr.lng,
    lat: attr.lat,
    title: `${index + 1}. ${attr.name}`,
    content: `<div style="padding:8px"><strong>${attr.name}</strong><br/>评分：${attr.rating} | ${formatPrice(attr.ticketPrice)}</div>`,
  }));

  // 路线点
  const routePoints = attractions.map((attr) => ({
    lng: attr.lng,
    lat: attr.lat,
  }));

  return (
    <div className="planning-result-page">
      {/* 顶部 */}
      <div className="planning-result-header">
        <h1>
          <CheckCircleOutlined />
          规划完成 - {planData?.cityName || '目的地'}
        </h1>
        <div className="planning-result-header-actions">
          <Button
            ghost
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate('/travel-request')}
          >
            返回修改
          </Button>
          <Button
            type="primary"
            ghost
            icon={<EyeOutlined />}
            onClick={handleViewDetail}
            style={{ background: 'rgba(255,255,255,0.2)', borderColor: 'rgba(255,255,255,0.5)', color: '#fff' }}
          >
            查看详细行程
          </Button>
        </div>
      </div>

      <div className="planning-result-content">
        <div className="planning-result-layout">
          {/* 左侧地图 */}
          <div className="planning-result-map">
            <div className="planning-result-map-header">
              <span className="planning-result-map-title">
                <EnvironmentOutlined style={{ color: '#1890ff' }} />
                路线地图
              </span>
              <div className="planning-result-map-actions">
                <Tag color="blue">{attractions.length} 个景点</Tag>
                <Tag color="green">{planData?.days || 3} 天行程</Tag>
              </div>
            </div>
            <MapView
              center={planData?.center || [116.404, 39.915]}
              zoom={13}
              markers={markers}
              routes={[routePoints]}
              height="500px"
            />
          </div>

          {/* 右侧景点列表 */}
          <div className="planning-result-sidebar">
            {/* 景点列表 */}
            <div className="planning-result-list">
              <div className="planning-result-list-header">
                <span className="planning-result-list-title">推荐景点</span>
                <span className="planning-result-list-count">
                  按推荐顺序排列
                </span>
              </div>
              <div className="attraction-list">
                {attractions.map((attr, index) => (
                  <div
                    key={attr.id || index}
                    className={`attraction-list-item ${activeIndex === index ? 'active' : ''}`}
                    onClick={() => setActiveIndex(index)}
                  >
                    <div className="attraction-list-index">{index + 1}</div>
                    <div className="attraction-list-info">
                      <div className="attraction-list-name">{attr.name}</div>
                      <div className="attraction-list-meta">
                        <span className="attraction-list-score">
                          {attr.rating}分
                        </span>
                        <span>{attr.type}</span>
                        <span>{formatPrice(attr.ticketPrice)}</span>
                      </div>
                    </div>
                    <ScoreBar
                      score={attr.score || attr.rating}
                      maxScore={5}
                      size="small"
                    />
                  </div>
                ))}
              </div>
            </div>

            {/* 行程概览 */}
            <div className="planning-result-overview">
              <div className="overview-title">
                <ClockCircleOutlined /> 行程概览
              </div>
              <div className="overview-stats">
                <div className="overview-stat">
                  <div className="overview-stat-value">{planData?.days || 3}</div>
                  <div className="overview-stat-label">旅行天数</div>
                </div>
                <div className="overview-stat">
                  <div className="overview-stat-value">{attractions.length}</div>
                  <div className="overview-stat-label">推荐景点</div>
                </div>
                <div className="overview-stat">
                  <div className="overview-stat-value">
                    {formatDuration(planData?.totalDuration || 480)}
                  </div>
                  <div className="overview-stat-label">总游玩时长</div>
                </div>
                <div className="overview-stat">
                  <div className="overview-stat-value">
                    {formatPrice(planData?.totalCost || 800)}
                  </div>
                  <div className="overview-stat-label">预估总费用</div>
                </div>
              </div>
            </div>

            {/* 操作按钮 */}
            <div className="planning-result-actions">
              <Button
                type="primary"
                icon={<EyeOutlined />}
                onClick={handleViewDetail}
                block
              >
                查看完整行程
              </Button>
              <Button
                icon={<ReloadOutlined />}
                onClick={handleReoptimize}
                block
              >
                重新优化路线
              </Button>
              <Button
                icon={<ShareAltOutlined />}
                block
              >
                分享行程
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// 生成模拟数据
function generateMockData(state) {
  const cityName = state.selectedCity?.name || '北京';
  const center = state.selectedCity?.center || [116.404, 39.915];

  const cityAttractions = {
    '北京': [
      { id: 1, name: '故宫博物院', type: '历史古迹', rating: 4.9, score: 4.9, ticketPrice: 60, lng: 116.397, lat: 39.918, duration: 180, popularity: 98 },
      { id: 2, name: '天安门广场', type: '历史古迹', rating: 4.8, score: 4.8, ticketPrice: 0, lng: 116.397, lat: 39.905, duration: 60, popularity: 99 },
      { id: 3, name: '颐和园', type: '皇家园林', rating: 4.8, score: 4.8, ticketPrice: 30, lng: 116.275, lat: 39.999, duration: 150, popularity: 95 },
      { id: 4, name: '八达岭长城', type: '历史古迹', rating: 4.7, score: 4.7, ticketPrice: 40, lng: 116.016, lat: 40.358, duration: 240, popularity: 97 },
      { id: 5, name: '南锣鼓巷', type: '文艺街区', rating: 4.5, score: 4.5, ticketPrice: 0, lng: 116.403, lat: 39.937, duration: 90, popularity: 88 },
      { id: 6, name: '天坛公园', type: '历史古迹', rating: 4.7, score: 4.7, ticketPrice: 15, lng: 116.410, lat: 39.882, duration: 120, popularity: 92 },
    ],
    '上海': [
      { id: 1, name: '外滩', type: '地标建筑', rating: 4.8, score: 4.8, ticketPrice: 0, lng: 121.490, lat: 31.240, duration: 90, popularity: 98 },
      { id: 2, name: '东方明珠', type: '地标建筑', rating: 4.6, score: 4.6, ticketPrice: 199, lng: 121.495, lat: 31.242, duration: 120, popularity: 95 },
      { id: 3, name: '豫园', type: '古典园林', rating: 4.5, score: 4.5, ticketPrice: 40, lng: 121.492, lat: 31.227, duration: 90, popularity: 90 },
      { id: 4, name: '上海迪士尼', type: '主题乐园', rating: 4.7, score: 4.7, ticketPrice: 475, lng: 121.657, lat: 31.144, duration: 480, popularity: 96 },
      { id: 5, name: '南京路步行街', type: '购物街区', rating: 4.4, score: 4.4, ticketPrice: 0, lng: 121.478, lat: 31.235, duration: 120, popularity: 88 },
    ],
  };

  const attractions = cityAttractions[cityName] || cityAttractions['北京'];

  return {
    cityName,
    center,
    days: 3,
    attractions,
    totalDuration: attractions.reduce((sum, a) => sum + (a.duration || 0), 0),
    totalCost: attractions.reduce((sum, a) => sum + (a.ticketPrice || 0), 0),
    dailyPlans: [
      {
        day: 1,
        title: '历史文化之旅',
        attractions: attractions.slice(0, 2),
      },
      {
        day: 2,
        title: '园林探索之旅',
        attractions: attractions.slice(2, 4),
      },
      {
        day: 3,
        title: '休闲体验之旅',
        attractions: attractions.slice(4),
      },
    ],
  };
}

export default PlanningResult;
