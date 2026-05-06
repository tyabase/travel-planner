import { useNavigate } from 'react-router-dom';
import { Button } from 'antd';
import {
  CompassOutlined,
  RocketOutlined,
  SafetyCertificateOutlined,
  ThunderboltOutlined,
  GlobalOutlined,
  HeartOutlined,
} from '@ant-design/icons';
import './Home.css';

/**
 * 首页 - 旅行规划系统入口
 */
function Home() {
  const navigate = useNavigate();

  const features = [
    {
      icon: <CompassOutlined />,
      name: '智能推荐',
      desc: '基于AI算法，为您推荐最适合的景点和路线',
    },
    {
      icon: <ThunderboltOutlined />,
      name: '快速规划',
      desc: '一键生成完整行程，节省大量规划时间',
    },
    {
      icon: <SafetyCertificateOutlined />,
      name: '交通提醒',
      desc: '实时交通信息，让您的出行更加顺畅',
    },
    {
      icon: <GlobalOutlined />,
      name: '全面覆盖',
      desc: '覆盖全国主要城市和热门旅游景点',
    },
  ];

  return (
    <div className="home-page">
      {/* 顶部导航 */}
      <header className="home-header">
        <div className="home-logo">
          <CompassOutlined className="logo-icon" />
          <span>智游规划</span>
        </div>
        <nav className="home-nav">
          <a href="#features">功能特色</a>
          <a onClick={() => navigate('/city-select')}>开始规划</a>
        </nav>
      </header>

      {/* 主视觉区域 */}
      <section className="home-hero">
        <div className="home-hero-content">
          <div className="home-hero-badge">
            <RocketOutlined /> AI驱动的智能旅行规划
          </div>
          <h1 className="home-hero-title">
            让每一次旅行<br />都成为美好回忆
          </h1>
          <p className="home-hero-subtitle">
            告别繁琐的旅行攻略，让AI为您量身定制完美行程。<br />
            智能推荐景点、优化路线、实时交通提醒，一站式解决旅行规划难题。
          </p>

          {/* 统计数据 */}
          <div className="home-stats">
            <div className="home-stat-item">
              <div className="home-stat-value">200+</div>
              <div className="home-stat-label">覆盖城市</div>
            </div>
            <div className="home-stat-item">
              <div className="home-stat-value">5000+</div>
              <div className="home-stat-label">精选景点</div>
            </div>
            <div className="home-stat-item">
              <div className="home-stat-value">98%</div>
              <div className="home-stat-label">用户满意度</div>
            </div>
          </div>

          {/* 操作按钮 */}
          <div className="home-hero-actions">
            <Button
              type="primary"
              size="large"
              icon={<CompassOutlined />}
              onClick={() => navigate('/city-select')}
              style={{
                background: '#fff',
                color: '#764ba2',
                border: 'none',
                fontWeight: 700,
              }}
            >
              开始规划旅行
            </Button>
            <Button
              size="large"
              ghost
              icon={<HeartOutlined />}
              style={{
                borderColor: 'rgba(255,255,255,0.5)',
                color: '#fff',
              }}
            >
              了解更多
            </Button>
          </div>
        </div>
      </section>

      {/* 功能特色 */}
      <section className="home-features" id="features">
        <h2 className="home-features-title">为什么选择智游规划</h2>
        <p className="home-features-subtitle">
          我们致力于为您提供最智能、最便捷的旅行规划体验
        </p>
        <div className="home-features-grid">
          {features.map((feature, index) => (
            <div key={index} className="home-feature-card">
              <div className="home-feature-icon">{feature.icon}</div>
              <div className="home-feature-name">{feature.name}</div>
              <div className="home-feature-desc">{feature.desc}</div>
            </div>
          ))}
        </div>
      </section>

      {/* 底部 */}
      <footer className="home-footer">
        智游规划 - AI驱动的智能旅行规划系统 | 让旅行更简单
      </footer>
    </div>
  );
}

export default Home;
