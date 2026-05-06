import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Spin, message, Tag } from 'antd';
import {
  ArrowLeftOutlined,
  DownloadOutlined,
  FileImageOutlined,
  FileTextOutlined,
  ShareAltOutlined,
  EnvironmentOutlined,
  CalendarOutlined,
  ClockCircleOutlined,
  DollarOutlined,
  CarOutlined,
  BulbOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons';
import MapView from '../../components/MapView';
import RouteTimeline from '../../components/RouteTimeline';
import TrafficAlert from '../../components/TrafficAlert';
import { getState, setState } from '../../store/travelStore';
import { getItinerary, exportItinerary } from '../../api/itinerary';
import { formatDate, formatDuration, formatDistance, formatPrice, getWeekDay, getDateRange } from '../../utils/formatUtils';
import './ItineraryDetail.css';

/**
 * 行程详情页面
 */
function ItineraryDetail() {
  const { planId } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [activeDay, setActiveDay] = useState(0);
  const [itinerary, setItinerary] = useState(null);

  useEffect(() => {
    loadItinerary();
  }, [planId]);

  async function loadItinerary() {
    setLoading(true);
    try {
      const data = await getItinerary(planId);
      setItinerary(data);
      setState({ itinerary: data });
    } catch (error) {
      console.error('加载行程失败:', error);
      // 使用模拟数据
      const state = getState();
      const mockData = generateMockItinerary(state, planId);
      setItinerary(mockData);
    } finally {
      setLoading(false);
    }
  }

  // 导出行程
  async function handleExport(format) {
    try {
      message.loading(`正在导出${format.toUpperCase()}文件...`, 0);
      const data = await exportItinerary(planId, format);

      if (format !== 'json') {
        // 创建下载链接
        const url = window.URL.createObjectURL(new Blob([data]));
        const link = document.createElement('a');
        link.href = url;
        link.download = `旅行行程_${format}.${format === 'pdf' ? 'pdf' : 'png'}`;
        link.click();
        window.URL.revokeObjectURL(url);
      }

      message.destroy();
      message.success('导出成功！');
    } catch (error) {
      message.destroy();
      message.info('示例模式：导出功能需要后端支持');
    }
  }

  if (loading) {
    return (
      <div className="itinerary-detail-page" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh' }}>
        <Spin size="large" tip="加载行程详情...">
          <div style={{ padding: 50 }} />
        </Spin>
      </div>
    );
  }

  if (!itinerary) {
    return (
      <div className="itinerary-detail-page" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh', flexDirection: 'column', gap: 16 }}>
        <p style={{ color: '#999', fontSize: 16 }}>未找到行程信息</p>
        <Button type="primary" onClick={() => navigate('/')}>返回首页</Button>
      </div>
    );
  }

  const { dailyPlans = [], cityName = '目的地', trafficAlerts = [] } = itinerary;
  const currentDay = dailyPlans[activeDay] || {};
  const dateRange = getDateRange(itinerary.startDate, dailyPlans.length);

  // 当日地图标注
  const dayMarkers = (currentDay.segments || []).map((seg, index) => ({
    lng: seg.lng,
    lat: seg.lat,
    title: `${index + 1}. ${seg.name}`,
    content: `<div style="padding:8px"><strong>${seg.name}</strong><br/>${seg.startTime || ''} - ${seg.endTime || ''}</div>`,
  }));

  // 当日路线
  const dayRoute = (currentDay.segments || []).map((seg) => ({
    lng: seg.lng,
    lat: seg.lat,
  }));

  return (
    <div className="itinerary-detail-page">
      {/* 顶部 */}
      <div className="itinerary-detail-header">
        <div>
          <h1>
            <CalendarOutlined />
            {cityName} {dailyPlans.length}日行程
          </h1>
          <div className="itinerary-detail-header-info">
            <span><CalendarOutlined /> {formatDate(itinerary.startDate)} 出发</span>
            <span><ClockCircleOutlined /> {formatDuration(itinerary.totalDuration || 0)}</span>
            <span><DollarOutlined /> 预估 {formatPrice(itinerary.totalCost || 0)}</span>
          </div>
        </div>
        <div className="itinerary-detail-header-actions">
          <Button ghost icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)}>
            返回
          </Button>
          <Button
            type="primary"
            ghost
            icon={<DownloadOutlined />}
            onClick={() => handleExport('pdf')}
            style={{ background: 'rgba(255,255,255,0.2)', borderColor: 'rgba(255,255,255,0.5)', color: '#fff' }}
          >
            导出行程
          </Button>
        </div>
      </div>

      <div className="itinerary-detail-content">
        <div className="itinerary-detail-layout">
          {/* 左侧主体 */}
          <div className="itinerary-detail-main">
            {/* 日期切换 */}
            <div className="day-tabs">
              <div className="day-tabs-list">
                {dailyPlans.map((day, index) => (
                  <div
                    key={index}
                    className={`day-tab ${activeDay === index ? 'active' : ''}`}
                    onClick={() => setActiveDay(index)}
                  >
                    <div className="day-tab-date">
                      第{day.day || index + 1}天
                    </div>
                    <div className="day-tab-weekday">
                      {dateRange[index] ? `${formatDate(dateRange[index], 'MM/DD')} ${getWeekDay(dateRange[index])}` : ''}
                    </div>
                    <div className="day-tab-title">{day.title || ''}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* 交通提醒 */}
            {trafficAlerts.length > 0 && (
              <TrafficAlert alerts={trafficAlerts} onDismiss={() => {}} />
            )}

            {/* 地图 */}
            <div className="itinerary-map">
              <div className="itinerary-map-header">
                <EnvironmentOutlined style={{ color: '#1890ff' }} />
                {currentDay.title || `第${activeDay + 1}天`} 路线地图
              </div>
              <MapView
                center={dayRoute[0] ? [dayRoute[0].lng, dayRoute[0].lat] : (itinerary.center || [116.404, 39.915])}
                zoom={13}
                markers={dayMarkers}
                routes={dayRoute.length > 1 ? [dayRoute] : []}
                height="350px"
              />
            </div>

            {/* 时间线 */}
            <div className="itinerary-timeline">
              <RouteTimeline
                segments={currentDay.segments || []}
                onSegmentClick={(seg) => {
                  message.info(`${seg.name} - ${seg.description || ''}`);
                }}
                title={currentDay.title || `第${activeDay + 1}天行程`}
              />
            </div>
          </div>

          {/* 右侧面板 */}
          <div className="itinerary-detail-sidebar">
            {/* 行程摘要 */}
            <div className="itinerary-summary">
              <div className="itinerary-summary-title">
                <CalendarOutlined /> 行程摘要
              </div>
              <div className="summary-items">
                <div className="summary-item">
                  <span className="summary-item-label">
                    <EnvironmentOutlined /> 目的地
                  </span>
                  <span className="summary-item-value">{cityName}</span>
                </div>
                <div className="summary-item">
                  <span className="summary-item-label">
                    <CalendarOutlined /> 旅行天数
                  </span>
                  <span className="summary-item-value">{dailyPlans.length} 天</span>
                </div>
                <div className="summary-item">
                  <span className="summary-item-label">
                    <ClockCircleOutlined /> 总游玩时长
                  </span>
                  <span className="summary-item-value">
                    {formatDuration(itinerary.totalDuration || 0)}
                  </span>
                </div>
                <div className="summary-item">
                  <span className="summary-item-label">
                    <DollarOutlined /> 预估总费用
                  </span>
                  <span className="summary-item-value" style={{ color: '#ff4d4f' }}>
                    {formatPrice(itinerary.totalCost || 0)}
                  </span>
                </div>
                <div className="summary-item">
                  <span className="summary-item-label">
                    <CarOutlined /> 景点数量
                  </span>
                  <span className="summary-item-value">
                    {dailyPlans.reduce((sum, day) => sum + (day.segments?.length || 0), 0)} 个
                  </span>
                </div>
              </div>
            </div>

            {/* 导出 */}
            <div className="export-panel">
              <div className="export-panel-title">
                <DownloadOutlined /> 导出与分享
              </div>
              <div className="export-buttons">
                <Button
                  type="primary"
                  icon={<FileTextOutlined />}
                  onClick={() => handleExport('pdf')}
                  block
                >
                  导出PDF
                </Button>
                <Button
                  icon={<FileImageOutlined />}
                  onClick={() => handleExport('image')}
                  block
                >
                  导出图片
                </Button>
                <Button
                  icon={<ShareAltOutlined />}
                  block
                >
                  分享给好友
                </Button>
              </div>
            </div>

            {/* 旅行贴士 */}
            <div className="tips-panel">
              <div className="tips-panel-title">
                <BulbOutlined /> 旅行贴士
              </div>
              <div className="tip-item">
                <SafetyCertificateOutlined />
                <span>建议提前查看景点开放时间，部分景点周一闭馆</span>
              </div>
              <div className="tip-item">
                <SafetyCertificateOutlined />
                <span>高峰时段建议错峰出行，避开上午10点和下午2点</span>
              </div>
              <div className="tip-item">
                <SafetyCertificateOutlined />
                <span>随身携带身份证件，部分景点需要实名购票</span>
              </div>
              <div className="tip-item">
                <SafetyCertificateOutlined />
                <span>关注天气预报，合理安排室内外活动</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// 生成模拟行程数据
function generateMockItinerary(state, planId) {
  const cityName = state.selectedCity?.name || '北京';
  const center = state.selectedCity?.center || [116.404, 39.915];
  const startDate = state.travelRequest?.startDate || new Date().toISOString().split('T')[0];

  const plans = {
    '北京': {
      dailyPlans: [
        {
          day: 1,
          title: '皇城文化之旅',
          segments: [
            { name: '天安门广场', type: '历史古迹', lng: 116.397, lat: 39.905, startTime: '08:00', endTime: '09:00', duration: 60, description: '观看升旗仪式，感受庄严氛围', transport: '步行 10分钟' },
            { name: '故宫博物院', type: '历史古迹', lng: 116.397, lat: 39.918, startTime: '09:00', endTime: '12:00', duration: 180, description: '游览明清两代皇宫，欣赏珍贵文物', transport: '步行 5分钟' },
            { name: '景山公园', type: '城市公园', lng: 116.397, lat: 39.925, startTime: '12:30', endTime: '13:30', duration: 60, description: '登顶俯瞰故宫全景', transport: '步行 15分钟' },
            { name: '南锣鼓巷', type: '文艺街区', lng: 116.403, lat: 39.937, startTime: '14:00', endTime: '16:00', duration: 120, description: '漫步胡同，品尝特色小吃', transport: '地铁 20分钟' },
          ],
        },
        {
          day: 2,
          title: '皇家园林之旅',
          segments: [
            { name: '颐和园', type: '皇家园林', lng: 116.275, lat: 39.999, startTime: '08:30', endTime: '11:30', duration: 180, description: '游览中国最大的皇家园林', transport: '地铁 40分钟' },
            { name: '圆明园', type: '历史遗迹', lng: 116.298, lat: 40.009, startTime: '12:00', endTime: '14:00', duration: 120, description: '感受历史沧桑，铭记历史', transport: '公交 15分钟' },
            { name: '清华大学', type: '高等学府', lng: 116.326, lat: 40.000, startTime: '14:30', endTime: '16:00', duration: 90, description: '参观中国最高学府', transport: '步行 20分钟' },
            { name: '中关村', type: '科技街区', lng: 116.316, lat: 39.982, startTime: '16:30', endTime: '18:00', duration: 90, description: '感受中国硅谷的科技氛围', transport: '地铁 10分钟' },
          ],
        },
        {
          day: 3,
          title: '长城壮游之旅',
          segments: [
            { name: '八达岭长城', type: '历史古迹', lng: 116.016, lat: 40.358, startTime: '07:00', endTime: '12:00', duration: 300, description: '登临万里长城，感受壮丽山河', transport: '巴士 90分钟' },
            { name: '明十三陵', type: '历史古迹', lng: 116.221, lat: 40.253, startTime: '13:30', endTime: '15:30', duration: 120, description: '参观明代皇帝陵寝群', transport: '巴士 30分钟' },
            { name: '鸟巢水立方', type: '地标建筑', lng: 116.391, lat: 39.993, startTime: '17:00', endTime: '19:00', duration: 120, description: '欣赏奥运场馆夜景', transport: '巴士 60分钟' },
          ],
        },
      ],
      trafficAlerts: [
        { id: 1, level: 'warning', title: '八达岭长城交通管制', message: '周末及节假日八达岭高速易拥堵，建议提前出发或选择工作日前往', suggestion: '建议早上7点前出发，或选择乘坐市郊铁路S2线' },
        { id: 2, level: 'info', title: '故宫门票预约提醒', message: '故宫实行实名制预约购票，每日限流8万人次', suggestion: '请提前在故宫博物院官网或微信小程序预约门票' },
        { id: 3, level: 'success', title: '地铁出行推荐', message: '北京市内景点间地铁出行最为便捷，建议办理一卡通', suggestion: '可在地铁站自助机购买交通卡，享受折扣优惠' },
      ],
    },
  };

  const cityPlan = plans[cityName] || plans['北京'];

  return {
    planId,
    cityName,
    center,
    startDate,
    days: cityPlan.dailyPlans.length,
    totalDuration: cityPlan.dailyPlans.reduce(
      (sum, day) => sum + day.segments.reduce((s, seg) => s + (seg.duration || 0), 0), 0
    ),
    totalCost: 800,
    dailyPlans: cityPlan.dailyPlans,
    trafficAlerts: cityPlan.trafficAlerts,
  };
}

export default ItineraryDetail;
